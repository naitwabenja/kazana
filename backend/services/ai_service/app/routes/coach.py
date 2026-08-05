"""AI Career Coach - Conversational career advisor with RAG and memory."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Request
from kazana_shared.interfaces.ai_provider import (
    AICompletionRequest,
    AIMessage,
    AIProvider,
)
from kazana_shared.observability.logger import get_logger
from kazana_shared.observability.metrics import (
    ai_request_duration_seconds,
    ai_requests_total,
)
from kazana_shared.security.pii import sanitize_pii
from pydantic import BaseModel, Field

from ..dependencies import get_ai_provider
from ..services.memory import ConversationMemory
from ..services.rag import RAGService

router = APIRouter()
logger = get_logger("ai-service.coach")


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    conversation_id: str | None = None
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)


class ChatResponse(BaseModel):
    reply: str
    conversation_id: str
    sources: list[dict] = []


class AnalyzeRequest(BaseModel):
    profile_data: dict | None = None


class AnalyzeResponse(BaseModel):
    personality_type: str
    top_skills: list[dict]
    skill_gaps: list[dict]
    recommended_careers: list[dict]
    roadmap_summary: str
    confidence_score: float


@router.post("/chat", response_model=ChatResponse)
async def chat(
    chat_request: ChatRequest,
    request: Request,
    ai_provider: AIProvider = Depends(get_ai_provider),
    memory: ConversationMemory = Depends(),
    rag: RAGService = Depends(),
) -> ChatResponse:
    """Conversational AI career coaching with RAG and memory."""
    with ai_request_duration_seconds.labels(
        provider=ai_provider.get_provider_name(),
        model=ai_provider.get_model_name(),
    ).time():
        ai_requests_total.labels(
            provider=ai_provider.get_provider_name(),
            model=ai_provider.get_model_name(),
        ).inc()

        conversation_id = chat_request.conversation_id
        if not conversation_id:
            conversation_id = memory.create_conversation()
            await memory.add_message(
                conversation_id,
                "system",
                "You are Kazana AI, an expert career coach. You help users discover their strengths, "
                "identify skill gaps, plan learning paths, prepare for interviews, and find career "
                "opportunities. You are empathetic, practical, and focused on the Kenyan and East African "
                "job market. You give actionable advice based on real market conditions.\n\n"
                "When discussing skills, always consider:\n"
                "1. The user's current skill level\n"
                "2. Market demand in Kenya/East Africa\n"
                "3. Practical next steps\n"
                "4. Alternative paths if the primary path is blocked",
            )

        # Store the user message
        await memory.add_message(conversation_id, "user", chat_request.message)

        # Retrieve relevant context from RAG
        context_docs = []
        if rag.is_enabled():
            context_docs = await rag.search(
                chat_request.message, top_k=3
            )

        # Build conversation context
        history = await memory.get_history(conversation_id)
        messages = []
        for msg in history:
            messages.append(
                AIMessage(role=msg["role"], content=sanitize_pii(msg["content"]))
            )

        system_prompt = (
            "You are Kazana AI, an expert career coach focused on the Kenyan and East African job market.\n"
            "Provide practical, actionable advice. Be specific about skills, timelines, and resources.\n"
            "Use the following context from the knowledge base to inform your response.\n\n"
            f"Context:\n{json.dumps([sanitize_pii(d['content']) for d in context_docs], indent=2)}"
        )

        ai_request = AICompletionRequest(
            messages=messages,
            system_prompt=system_prompt,
            temperature=chat_request.temperature,
            max_tokens=2048,
        )

        response = await ai_provider.complete(ai_request)

        # Store the AI response
        await memory.add_message(conversation_id, "assistant", response.content)

    return ChatResponse(
        reply=response.content,
        conversation_id=conversation_id,
        sources=[{"title": d.get("title", ""), "url": d.get("url", "")} for d in context_docs],
    )


@router.get("/history/{conversation_id}")
async def get_conversation_history(
    conversation_id: str,
    memory: ConversationMemory = Depends(),
) -> list[dict]:
    """Retrieve conversation history."""
    history = await memory.get_history(conversation_id)
    if not history:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return history


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_profile(
    analyze_request: AnalyzeRequest,
    ai_provider: AIProvider = Depends(get_ai_provider),
) -> AnalyzeResponse:
    """AI-powered career profile analysis."""
    with ai_request_duration_seconds.labels(
        provider=ai_provider.get_provider_name(),
        model=ai_provider.get_model_name(),
    ).time():
        ai_requests_total.labels(
            provider=ai_provider.get_provider_name(),
            model=ai_provider.get_model_name(),
        ).inc()

        system_prompt = (
            "You are a career analysis AI. Analyze the user's profile and provide:\n"
            "1. Personality type assessment\n"
            "2. Top demonstrated skills (with confidence scores)\n"
            "3. Skill gaps (areas for improvement)\n"
            "4. Recommended career paths\n"
            "5. A personalized learning roadmap summary\n"
            "Respond in JSON format."
        )

        messages = [
            AIMessage(
                role="user",
                content=f"Analyze the career profile. Consider skills, project history, "
                "assessments, and learning progress. "
                f"Additional profile data: {json.dumps(sanitize_pii(json.dumps(analyze_request.profile_data or {})))}",
            )
        ]

        ai_request = AICompletionRequest(
            messages=messages,
            system_prompt=system_prompt,
            temperature=0.3,
            max_tokens=2048,
        )

        response = await ai_provider.complete(ai_request)

        try:
            result = json.loads(response.content)
            return AnalyzeResponse(
                personality_type=result.get("personality_type", "Unknown"),
                top_skills=result.get("top_skills", []),
                skill_gaps=result.get("skill_gaps", []),
                recommended_careers=result.get("recommended_careers", []),
                roadmap_summary=result.get("roadmap_summary", ""),
                confidence_score=result.get("confidence_score", 0.0),
            )
        except json.JSONDecodeError:
            logger.error("Failed to parse AI response as JSON")
            raise HTTPException(
                status_code=500,
                detail="AI analysis failed to produce valid output",
            )