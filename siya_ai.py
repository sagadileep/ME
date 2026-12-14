# Siya - her AI connection (the public study app keeps using ai.py)
# With ANTHROPIC_API_KEY in the secrets, Siya uses Claude: Sonnet for her replies (warm, careful writing)
# and Haiku for quick background jobs (picking verses, updating notes). Without it, she uses Gemini.
# Replies are streamed: the words appear while she is still writing.
# If Claude fails (key expired, no credit, outage), Siya quietly falls back to Gemini.

import base64
import os

from dotenv import load_dotenv

load_dotenv()

REPLY_MODEL = "claude-sonnet-5-5"   # change to "claude-haiku-5-5" for the cheapest Siya
FAST_MODEL = "claude-haiku-5-5"
GEMINI_MODEL = "gemini-3.6-flash"
MAX_TOKENS = 700

_claude = None
_gemini = None


def using_claude():
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def claude():
    global _claude
    if _claude is None:
        import anthropic
        _claude = anthropic.Anthropic()          # reads ANTHROPIC_API_KEY itself
    return _claude


def gemini():
    global _gemini
    if _gemini is None:
        from google import genai
        _gemini = genai.Client()                 # reads GEMINI_API_KEY itself
    return _gemini


def claude_content(prompt, image):
    if image is None:
        return prompt
    picture = {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(image).decode()}
    return [{"type": "image", "source": picture}, {"type": "text", "text": prompt}]


def gemini_content(prompt, image):
    if image is None:
        return prompt
    from google.genai import types
    return [types.Part.from_bytes(data=image, mime_type="image/jpeg"), prompt]


def ask_fast(prompt, image=None):
    # A quick background answer, all at once. image: optional JPEG bytes.
    if using_claude():
        try:
            message = claude().messages.create(model=FAST_MODEL, max_tokens=MAX_TOKENS,
                                               messages=[{"role": "user", "content": claude_content(prompt, image)}])
            return "".join(block.text for block in message.content if block.type == "text")
        except Exception as error:
            print(f"Claude failed, using Gemini: {type(error).__name__}", flush=True)
    return gemini().models.generate_content(model=GEMINI_MODEL, contents=gemini_content(prompt, image)).text


def stream_reply(prompt, image=None):
    # Siya's reply, piece by piece, so it can appear on screen while she writes.
    started = False
    if using_claude():
        try:
            with claude().messages.stream(model=REPLY_MODEL, max_tokens=MAX_TOKENS,
                                          messages=[{"role": "user", "content": claude_content(prompt, image)}]) as stream:
                for text in stream.text_stream:
                    started = True
                    yield text
            return
        except Exception as error:
            print(f"Claude failed, using Gemini: {type(error).__name__}", flush=True)
            if started:
                return            # half a reply is already on screen; don't add a second one
    for chunk in gemini().models.generate_content_stream(model=GEMINI_MODEL, contents=gemini_content(prompt, image)):
        if chunk.text:
            yield chunk.text
