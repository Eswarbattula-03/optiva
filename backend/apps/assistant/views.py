from django.conf import settings
from django.shortcuts import render

from .models import AIConversation


def assistant_page(request):
    conv_id = request.session.get("ai_conversation_id")
    conversation = None
    messages_list = []
    if conv_id:
        conversation = AIConversation.objects.filter(session_id=conv_id).first()
        if conversation:
            messages_list = list(conversation.messages.all())
    return render(
        request,
        "assistant/assistant.html",
        {
            "conversation": conversation,
            "messages_list": messages_list,
            "ai_configured": bool(settings.GEMINI_API_KEY or settings.OPENAI_API_KEY),
            "ai_provider": settings.AI_PROVIDER if (settings.GEMINI_API_KEY or settings.OPENAI_API_KEY) else "OPTIVA Smart Engine",
        },
    )
