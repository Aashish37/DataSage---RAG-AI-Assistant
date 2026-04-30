from __future__ import annotations

import re

from openai import OpenAI

from app.config import Settings


class AnswerGenerator:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.client = OpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None

    def generate(self, question: str, contexts: list[str]) -> str:
        if not contexts:
            return (
                "I could not find relevant context in the ingested documents. "
                "Upload PDFs or CSV files first, then ask a question about their contents."
            )

        context_block = "\n\n---\n\n".join(contexts)
        if self.client:
            return self._generate_with_openai(question, context_block)

        return self._generate_local_answer(question, contexts)

    def _generate_with_openai(self, question: str, context_block: str) -> str:
        response = self.client.chat.completions.create(
            model=self.settings.openai_model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a retrieval-augmented assistant. Answer only from the "
                        "provided context. If the context is insufficient, say what is missing."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Context:\n{context_block}\n\nQuestion: {question}",
                },
            ],
            temperature=0.2,
        )
        return response.choices[0].message.content or ""

    def _generate_local_answer(self, question: str, contexts: list[str]) -> str:
        structured_answer = self._try_structured_answer(question, contexts)
        if structured_answer:
            return structured_answer

        compact_context = "\n\n".join(self._trim(context, 700) for context in contexts[:3])
        return (
            "Based on the most relevant ingested context, here is what I found:\n\n"
            f"{compact_context}\n\n"
            "Set OPENAI_API_KEY in your environment to enable a generative LLM answer "
            "over this retrieved context."
        )

    def _trim(self, text: str, limit: int) -> str:
        normalized = " ".join(text.split())
        if len(normalized) <= limit:
            return normalized
        return normalized[: limit - 3].rstrip() + "..."

    def _try_structured_answer(self, question: str, contexts: list[str]) -> str | None:
        question_lower = question.lower()
        wants_highest = any(term in question_lower for term in ["highest", "largest", "maximum", "max"])
        wants_lowest = any(term in question_lower for term in ["lowest", "smallest", "minimum", "min"])
        metric = None
        for candidate in ["revenue", "customers"]:
            if candidate in question_lower:
                metric = candidate
                break

        if not metric or not (wants_highest or wants_lowest):
            return None

        rows = []
        row_pattern = re.compile(
            rf"quarter:\s*(?P<quarter>[^;]+);\s*{metric}:\s*(?P<value>[\d,.]+)",
            re.IGNORECASE,
        )
        for context in contexts:
            for match in row_pattern.finditer(context):
                value = float(match.group("value").replace(",", ""))
                rows.append((match.group("quarter").strip(), value))

        if not rows:
            return None

        quarter, value = max(rows, key=lambda item: item[1]) if wants_highest else min(rows, key=lambda item: item[1])
        direction = "highest" if wants_highest else "lowest"
        formatted_value = f"{value:,.0f}"
        return f"The {direction} {metric} was in {quarter}, with {metric} of {formatted_value}."
