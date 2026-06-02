"""AI proposal generation — Claude, GPT-4o, or local Ollama."""
import requests
from typing import Generator
from models import Project, AIModel


def _build_prompt(project: Project, profile: str, template: str) -> str:
    skills = ", ".join(project.skills) if project.skills else "N/A"
    budget = f"{project.currency}{project.min_budget}–{project.currency}{project.max_budget} ({project.project_type})"
    instructions = (
        template
        .replace("{title}", project.title)
        .replace("{budget}", budget)
        .replace("{skills}", skills)
        .replace("{profile}", profile)
    )
    return (
        f"Project title: {project.title}\n"
        f"Budget: {budget}\n"
        f"Required skills: {skills}\n"
        f"Project description:\n{project.desc}\n\n"
        f"Freelancer profile:\n{profile}\n\n"
        f"Instructions:\n{instructions}"
    )


def generate_claude(
    project: Project,
    profile: str,
    template: str,
    api_key: str,
    stream: bool = True,
) -> Generator[str, None, None]:
    import anthropic
    client = anthropic.Anthropic(api_key=api_key)
    prompt = _build_prompt(project, profile, template)

    with client.messages.stream(
        model="claude-sonnet-4-6",
        max_tokens=600,
        system="You are an expert freelancer writing winning bid proposals. Be specific, concise, and confident.",
        messages=[{"role": "user", "content": prompt}],
    ) as stream_obj:
        for text in stream_obj.text_stream:
            yield text


def generate_openai(
    project: Project,
    profile: str,
    template: str,
    api_key: str,
    stream: bool = True,
) -> Generator[str, None, None]:
    import openai
    client = openai.OpenAI(api_key=api_key)
    prompt = _build_prompt(project, profile, template)

    response = client.chat.completions.create(
        model="gpt-4o",
        max_tokens=600,
        stream=True,
        messages=[
            {"role": "system", "content": "You are an expert freelancer writing winning bid proposals. Be specific, concise, and confident."},
            {"role": "user", "content": prompt},
        ],
    )
    for chunk in response:
        delta = chunk.choices[0].delta
        if delta.content:
            yield delta.content


def generate_ollama(
    project: Project,
    profile: str,
    template: str,
    base_url: str,
    model: str,
) -> Generator[str, None, None]:
    prompt = _build_prompt(project, profile, template)
    url = base_url.rstrip("/") + "/api/generate"
    resp = requests.post(
        url,
        json={"model": model, "prompt": prompt, "stream": True},
        stream=True,
        timeout=60,
    )
    resp.raise_for_status()
    import json
    for line in resp.iter_lines():
        if line:
            try:
                chunk = json.loads(line)
                if chunk.get("response"):
                    yield chunk["response"]
                if chunk.get("done"):
                    break
            except Exception:
                continue


def generate_proposal(
    project: Project,
    profile: str,
    template: str,
    model: AIModel,
    config: dict,
) -> Generator[str, None, None]:
    if model == AIModel.CLAUDE:
        yield from generate_claude(project, profile, template, config.get("anthropic_key", ""))
    elif model == AIModel.OPENAI:
        yield from generate_openai(project, profile, template, config.get("openai_key", ""))
    elif model == AIModel.OLLAMA:
        yield from generate_ollama(
            project, profile, template,
            config.get("ollama_base_url", "http://localhost:11434"),
            config.get("ollama_model", "llama3"),
        )
