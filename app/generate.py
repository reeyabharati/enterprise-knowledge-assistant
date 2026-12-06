import os
import sys

from dotenv import load_dotenv

from app.retrieve import search

load_dotenv()

PROVIDER = os.getenv("LLM_PROVIDER", "gemini")  # gemini | ollama | anthropic
MODEL = os.getenv("LLM_MODEL", "")
TOP_K = 5

SYSTEM_PROMPT = """You are an enterprise knowledge assistant.
Answer the user's question using ONLY the numbered context passages provided.

Rules:
- After each statement, cite the passages you used like [1] or [2].
- If the passages do not contain the answer, reply exactly: "I couldn't find this in the provided documents."
- Do not use outside knowledge and do not guess."""


def build_context(chunks):
    parts = []
    for i, c in enumerate(chunks, start=1):
        parts.append(f"[{i}] (source: {c['source']}, page {c['page']})\n{c['text']}")
    return "\n\n".join(parts)


def call_llm(system, user):
    if not MODEL:
        raise ValueError("Set LLM_MODEL in your .env file.")

    if PROVIDER == "gemini":
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        response = client.models.generate_content(
            model=MODEL,
            contents=user,
            config=types.GenerateContentConfig(system_instruction=system, temperature=0),
        )
        return response.text

    if PROVIDER == "ollama":
        import ollama

        response = ollama.chat(
            model=MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            options={"temperature": 0},
        )
        return response["message"]["content"]

    if PROVIDER == "anthropic":
        from anthropic import Anthropic

        client = Anthropic()
        response = client.messages.create(
            model=MODEL,
            max_tokens=800,
            temperature=0,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return response.content[0].text

    raise ValueError(f"Unknown LLM_PROVIDER: {PROVIDER}")


def answer_question(question, k=TOP_K):
    chunks = search(question, k=k)
    context = build_context(chunks)
    user_message = f"Context passages:\n\n{context}\n\nQuestion: {question}"

    answer = call_llm(SYSTEM_PROMPT, user_message)
    refused = answer.strip().lower().startswith("i couldn't find")

    sources = [] if refused else [
        {"n": i, "source": c["source"], "page": c["page"], "score": round(c["score"], 3)}
        for i, c in enumerate(chunks, start=1)
    ]
    return {"question": question, "answer": answer, "sources": sources, "refused": refused}


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "What are the functions of the NIST Cybersecurity Framework?"
    result = answer_question(question)
    print(f"Question: {result['question']}\n")
    print(result["answer"])
    print("\nSources:")
    for s in result["sources"]:
        print(f"  [{s['n']}] {s['source']} | page {s['page']} (score {s['score']})")