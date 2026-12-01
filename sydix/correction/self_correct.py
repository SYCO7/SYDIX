async def self_correct(connector, prompt: str, answer: str) -> str:
    correction_prompt = (
        f"{prompt}\n\n"
        f"A previous answer may be inaccurate:\n{answer}\n\n"
        "Answer again. Separate verified facts from uncertainty, "
        "and state clearly if you cannot verify a claim."
    )
    corrected = await connector.chat(correction_prompt)
    return corrected.strip()
