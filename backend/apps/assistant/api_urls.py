from django.urls import path
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle

from apps.analytics.models import SiteAnalytics
from apps.core.mongo_store import (
    log_ai_conversation,
    log_ai_interaction,
    log_analytics_event,
    log_user_activity,
)

from .models import AIConversation, AIMessage
from .services import generate_ai_reply


class AssistantAnonThrottle(AnonRateThrottle):
    rate = "30/minute"


class AssistantUserThrottle(UserRateThrottle):
    rate = "60/minute"


@api_view(["POST"])
@throttle_classes([AssistantAnonThrottle, AssistantUserThrottle])
def assistant_chat_api(request):
    message_text = str(request.data.get("message", "")).strip()
    if not message_text:
        return Response({"ok": False, "error": "Please enter a question."}, status=400)
    if len(message_text) > 1000:
        return Response({"ok": False, "error": "Message is too long (max 1000 characters)."}, status=400)

    conv_id = request.session.get("ai_conversation_id")
    conversation = AIConversation.objects.filter(session_id=conv_id).first() if conv_id else None
    if not conversation:
        conversation = AIConversation.objects.create(
            user=request.user if request.user.is_authenticated else None,
            title=message_text[:60],
        )
        request.session["ai_conversation_id"] = str(conversation.session_id)

    user_id = request.user.id if request.user.is_authenticated else None
    session_id_str = str(conversation.session_id)

    user_msg = AIMessage.objects.create(conversation=conversation, role="user", content=message_text)
    reply_text, provider_used, suggested_products = generate_ai_reply(message_text)
    assistant_msg = AIMessage.objects.create(
        conversation=conversation,
        role="assistant",
        content=reply_text,
        provider_used=provider_used,
        suggested_products=suggested_products,
    )
    SiteAnalytics.objects.create(
        event_type="ai_query",
        path=request.path,
        user=request.user if request.user.is_authenticated else None,
        metadata={"provider": provider_used},
    )

    # Non-blocking, deduplicated MongoDB document logging (never breaks API response)
    log_ai_conversation(
        session_id=session_id_str,
        user_id=user_id,
        title=conversation.title,
        metadata={"source": "web"},
        non_blocking=True,
    )
    log_ai_interaction(
        conversation_id=session_id_str,
        user_id=user_id,
        role="user",
        content=message_text,
        provider=provider_used,
        dedupe_key=f"web_msg:{user_msg.id}",
        non_blocking=True,
    )
    log_ai_interaction(
        conversation_id=session_id_str,
        user_id=user_id,
        role="assistant",
        content=reply_text,
        provider=provider_used,
        dedupe_key=f"web_msg:{assistant_msg.id}",
        non_blocking=True,
    )
    log_analytics_event(
        event_type="ai_query",
        path=request.path,
        user_id=user_id,
        metadata={"provider": provider_used, "source": "web"},
        dedupe_key=f"ai_query:{assistant_msg.id}",
        non_blocking=True,
    )

    return Response(
        {
            "ok": True,
            "conversation_id": str(conversation.session_id),
            "reply": reply_text,
            "provider": provider_used,
            "suggested_products": suggested_products,
        }
    )


@api_view(["POST"])
def assistant_reset_api(request):
    prev_conv_id = request.session.pop("ai_conversation_id", None)
    if prev_conv_id:
        log_user_activity(
            "ai_conversation_reset",
            user_id=request.user.id if request.user.is_authenticated else None,
            metadata={"source": "web", "session_id": str(prev_conv_id)[:120]},
            dedupe_key=f"ai_reset:{prev_conv_id}",
            non_blocking=True,
        )
    return Response({"ok": True})


urlpatterns = [
    path("chat/", assistant_chat_api, name="api-assistant-chat"),
    path("reset/", assistant_reset_api, name="api-assistant-reset"),
]
