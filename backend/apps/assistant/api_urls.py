from django.urls import path
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle

from apps.analytics.models import SiteAnalytics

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

    AIMessage.objects.create(conversation=conversation, role="user", content=message_text)
    reply_text, provider_used, suggested_products = generate_ai_reply(message_text)
    AIMessage.objects.create(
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
    request.session.pop("ai_conversation_id", None)
    return Response({"ok": True})


urlpatterns = [
    path("chat/", assistant_chat_api, name="api-assistant-chat"),
    path("reset/", assistant_reset_api, name="api-assistant-reset"),
]
