import re
import time

from app.assistant.education import format_explanation, glossary_answer, is_general_question, valid_general
from app.assistant.errors import AssistantError
from app.assistant.prompts import build_prompt
from app.assistant.retrieval import retrieve
from app.assistant.validation import references, render_answer, validate_answer
from app.assistant.retrieval import CVE_RE
from app.schemas.assistant import GeneratedAnswer, GeneratedClaim
from app.schemas.assistant import ChatResponse, RetrievalMetadata, TokenUsage


def chat(session, runtime, provider, request, settings):
    started = time.monotonic()
    if is_general_question(request.message):
        explanation = glossary_answer(request.message)
        model, usage, generation = None, None, "not_requested"
        if explanation is None and hasattr(provider, "generate_general"):
            import json
            result = provider.generate_general(json.dumps({"question": request.message}))
            explanation, model, generation = result.answer, result.model, "llm"
            usage = TokenUsage(**result.usage, approximate_input_tokens=(len(request.message) + 3) // 4)
        if explanation is not None:
            if not valid_general(explanation):
                raise AssistantError("invalid_explanation", "The generated explanation could not be displayed safely. Please rephrase the question.", 502)
            return ChatResponse(
                answer_type="general", answer=format_explanation(explanation), claims=[],
                supporting_cve_ids=[], sources=[],
                retrieval=RetrievalMetadata(rrf_k=settings.rag_rrf_k, keyword_candidates=0,
                    semantic_candidates=0, evidence_cve_ids=[], evidence_count=0, degraded=False,
                    warnings=[], latency_ms=0),
                model=model, usage=usage, insufficient_evidence=False, generation=generation,
                latency_ms=round((time.monotonic() - started) * 1000, 2),
            )
    evidence, metadata = retrieve(session, runtime, request, settings)
    missing_action = bool(
        re.search(
            r"\b(patch|remediation|remediate|upgrade|mitigation|workaround)\b",
            request.message,
            re.I,
        )
    ) and not any(item.fields["required_action"] for item in evidence)
    if evidence and missing_action:
        metadata.warnings.append(
            "Selected evidence has no explicit remediation action; linked advisory contents have not been fetched."
        )
    if not evidence or missing_action:
        return ChatResponse(
            answer=render_answer([], True),
            claims=[],
            supporting_cve_ids=[],
            sources=[],
            retrieval=metadata,
            model=None,
            usage=None,
            insufficient_evidence=True,
            generation="not_requested",
            latency_ms=round((time.monotonic() - started) * 1000, 2),
        )
    user_prompt, evidence, approximate_tokens = build_prompt(
        request, evidence, settings
    )
    metadata.evidence_cve_ids = [item.row.cve_id for item in evidence]
    metadata.evidence_count = len(evidence)
    result = provider.generate(user_prompt)
    generation = "llm"
    try:
        claims = validate_answer(result.answer, evidence)
    except AssistantError as error:
        # Only fall back for an explicit CVE with matching stored evidence.
        # Never display rejected model content.
        ids = {value.upper() for value in CVE_RE.findall(request.message)}
        if error.code != "ungrounded_answer" or len(ids) != 1:
            raise
        selected = [item for item in evidence if item.row.cve_id in ids]
        if not selected:
            raise
        question = request.message.lower()
        field = ("required_action" if re.search(r"patch|remediat|upgrade|mitigation|workaround", question)
                 else "cvss" if re.search(r"severity|score|cvss", question)
                 else "kev" if re.search(r"exploited|exploitation|kev", question)
                 else "published" if re.search(r"publish|date", question)
                 else "description")
        item = selected[0]
        value = item.fields[field]
        if len(value) < 3:
            raise
        fallback = GeneratedAnswer(insufficient_evidence=False, claims=[GeneratedClaim(
            kind="remediation" if field == "required_action" else "fact",
            cve_id=item.row.cve_id, field=field, text=value[:600], quote=value[:600])])
        claims = validate_answer(fallback, selected)
        generation = "evidence_fallback"
        metadata.warnings.append("Generated citations failed validation. Showing the matching stored evidence instead.")
    supporting = list(dict.fromkeys(claim.cve_id for claim in claims))
    sources = [
        source
        for item in evidence
        if item.row.cve_id in supporting
        for source in references(item.row)
    ]
    return ChatResponse(
        answer=render_answer(claims, result.answer.insufficient_evidence),
        claims=claims,
        supporting_cve_ids=supporting,
        sources=sources,
        retrieval=metadata,
        model=result.model,
        usage=TokenUsage(**result.usage, approximate_input_tokens=approximate_tokens),
        insufficient_evidence=result.answer.insufficient_evidence,
        generation=generation,
        latency_ms=round((time.monotonic() - started) * 1000, 2),
    )
