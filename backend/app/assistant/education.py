"""Beginner explanations of general concepts, separate from advisory evidence."""
import re

from app.assistant.retrieval import CVE_RE
from app.schemas.assistant import GeneralExplanation

# Stable terminology can be explained without querying advisories or loading a model.
GLOSSARY = {
    "csv": ("CSV", "Comma-Separated Values", "A plain-text format that stores table data in rows. Commas usually separate the values in each row.", ["Export reports and open them in spreadsheet apps.", "Exchange tabular data between programs."], "name,score\nAlice,85\nBob,92"),
    "cve": ("CVE", "Common Vulnerabilities and Exposures", "A public identifier system for known cybersecurity vulnerabilities. Each CVE ID identifies a particular reported issue.", ["Find the same vulnerability across different advisories.", "Track and discuss a specific issue."], "A CVE ID in an advisory can be searched in Vulnerability Explorer."),
    "cvss": ("CVSS", "Common Vulnerability Scoring System", "A standard for describing the technical severity of a vulnerability. Scores generally range from 0 to 10. A score alone does not tell you whether an attack occurred.", ["Compare technical severity.", "Help prioritize reviews alongside exposure evidence."], "A high score can prompt an earlier review, while the actual priority also depends on your environment."),
    "cpe": ("CPE", "Common Platform Enumeration", "A standard way to identify software, operating systems and hardware using structured names.", ["Match product identities with advisory records.", "Describe which products may be affected."], "A CPE name can identify a vendor and product for inventory matching."),
    "rag": ("RAG", "Retrieval-Augmented Generation", "A method that retrieves relevant information and supplies it to a language model to help produce an answer.", ["Ground answers in selected documents.", "Show source references alongside an explanation."], "VulnWatch retrieves stored advisories before preparing a CVE explanation."),
    "kev": ("KEV", "Known Exploited Vulnerabilities", "CISA maintains a catalog of vulnerabilities with evidence of exploitation in the wild. Absence from the catalog does not prove a vulnerability has never been exploited.", ["Identify vulnerabilities with documented exploitation.", "Support remediation prioritization."], "An analyst can check whether a CVE appears in the cached catalog."),
    "nvd": ("NVD", "National Vulnerability Database", "A US government vulnerability information database that provides records and enrichment for CVEs.", ["Look up vulnerability descriptions and available scores.", "Review product and reference metadata."], "A CVE record may have an NVD page with references and severity information."),
    "api": ("API", "Application Programming Interface", "A defined way for software programs to communicate with one another.", ["Let a website request data from a backend.", "Provide consistent endpoints for application features."], "The VulnWatch frontend calls the backend API to request an advisory."),
    "sql": ("SQL", "Structured Query Language", "A language used to read and change data in relational databases.", ["Query records from tables.", "Insert or update stored data."], "A query can select vulnerability records from a database table."),
    "cisa": ("CISA", "Cybersecurity and Infrastructure Security Agency", "A US agency that publishes cybersecurity guidance and maintains the known exploited vulnerabilities catalog.", ["Publish security guidance.", "Maintain the KEV catalog."], "VulnWatch can compare stored CVEs against a cached CISA catalog."),
    "rrf": ("RRF", "Reciprocal Rank Fusion", "A method for combining ranked result lists by giving more weight to items that appear near the top.", ["Combine keyword and semantic search results.", "Produce a single ordered list of candidates."], "VulnWatch can combine keyword matches and embedding search rankings."),
}

def is_general_question(message: str) -> bool:
    if CVE_RE.search(message) or re.search(r"\b(our|my|stored|this|that|these|latest|current|inventory|installed|advisories|vulnerabilities in|affected versions|patch for)\b", message, re.I):
        return False
    return bool(re.match(r"^\s*(what (?:is|are|does)\b|what does .+ stand for|explain\b|define\b|how does .+ work|difference between\b|what is the (?:difference|full form|meaning)\b)", message, re.I))

def glossary_answer(message: str):
    normalized = re.sub(r"[?!.]+$", "", message.strip().lower()).strip()
    for key, (topic, full, explanation, uses, example) in GLOSSARY.items():
        escaped = re.escape(key)
        patterns = [
            rf"(?:what is|what are|explain|define) (?:an? |the )?{escaped}",
            rf"what does {escaped} (?:mean|stand for)",
            rf"what is (?:the )?(?:full form|meaning) of {escaped}",
            rf"how does {escaped} work",
            rf"what is {escaped} and what is it used for",
        ]
        if any(re.fullmatch(pattern, normalized) for pattern in patterns):
            return GeneralExplanation(topic=topic, full_form=full, explanation=explanation, uses=uses, example=example)
    return None

def format_explanation(answer: GeneralExplanation) -> str:
    parts = [answer.topic + (f" — {answer.full_form}" if answer.full_form and answer.full_form.lower() != answer.topic.lower() else ""), answer.explanation,
             "Uses and key points\n" + "\n".join("• " + item for item in answer.uses), "Example\n" + answer.example]
    return "\n\n".join(parts)

def valid_general(answer: GeneralExplanation) -> bool:
    text = format_explanation(answer)
    return not (CVE_RE.search(text) or re.search(r"https?://|www\.|<[^>]+>", text, re.I)
                or any(not item.strip() or len(item) > 400 for item in answer.uses))
