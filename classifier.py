import re


def classify(message, config):
    """
    Classify a message as RELEVANT or IRRELEVANT.

    Returns the message dict enriched with:
      - category: "relevant" | "irrelevant"
      - score: int
      - matched_keywords: list[str]
    """
    body = message.get("body", "") or ""
    body_upper = body.upper()

    keywords = [k.upper() for k in config.get("relevant_keywords", [])]
    urgency_prefixes = [u.upper() for u in config.get("urgency_prefixes", [])]
    all_caps_threshold = config.get("all_caps_threshold", 5)

    score = 0
    matched = []

    # Urgency prefix check (high weight)
    for prefix in urgency_prefixes:
        if prefix in body_upper:
            score += 3
            if prefix not in matched:
                matched.append(prefix)

    # Keyword match (case-insensitive, word-boundary aware)
    for keyword in keywords:
        if keyword in urgency_prefixes:
            continue  # already counted above
        pattern = re.compile(re.escape(keyword), re.IGNORECASE | re.UNICODE)
        if pattern.search(body):
            score += 1
            matched.append(keyword)

    # ALL CAPS heuristic — count words that are all uppercase letters (3+ chars)
    all_caps_words = re.findall(r'\b[A-ZÆØÅ]{3,}\b', body)
    if len(all_caps_words) >= all_caps_threshold:
        score += 2

    category = "relevant" if score >= 1 else "irrelevant"

    return {
        **message,
        "category": category,
        "score": score,
        "matched_keywords": matched,
    }
