"""AI Tutor routes: verified ISL knowledge-grounded guidance with Cute 3D Robot."""

from __future__ import annotations

import json
import re

from flask import Blueprint, jsonify, render_template, request, session
from mysql.connector import Error as MySQLError

from backend.database.connection import get_db_cursor, log_user_activity
from backend.routes.auth import login_required

tutor_bp = Blueprint("tutor", __name__)


def _collapse_repeated_letters(text: str) -> str:
    """Collapse accidental repeated fingerspelled characters like HHHEELLO -> HELLO when 3+ repeats appear."""
    if not re.fullmatch(r"[A-Za-z\s]+", text):
        return text
    collapsed = re.sub(r"([A-Za-z])\1{2,}", r"\1", text)
    # Also collapse two-letter exact stutter pairs if whole string is short uppercase fingerspelling (e.g., HHII -> HI)
    if text.isupper() and len(text) >= 4 and len(set(text)) < len(text) / 1.5:
        collapsed = re.sub(r"([A-Z])\1+", r"\1", text)
    return collapsed


def build_tutor_reply(cursor, question: str, conversational: bool = False) -> dict[str, object]:
    """Generate a warm conversational + verified ISL AI Tutor reply from MySQL tables."""
    q_clean = str(question or "").strip()
    q_normalized = _collapse_repeated_letters(q_clean)
    q_lower = q_normalized.lower()

    cursor.execute("SELECT * FROM sign_vocabulary")
    vocab_rows = cursor.fetchall()
    cursor.execute("SELECT * FROM sign_sequences")
    sentence_rows = cursor.fetchall()

    # 0. Single alphabet sign sent during live sign-language conversation or tutor camera
    if re.fullmatch(r"[a-zA-Z]", q_normalized):
        ltr = q_normalized.upper()
        return {
            "reply": (
                f"I see your sign '{ltr}'! Keep holding letters to spell a word (like HELLO, WATER, or HELP), "
                "tap a suggested word below your camera, or ask me any question."
            ),
            "assistant_state": "Smiling",
            "matched_sign_key": ltr,
            "isl_gloss": f"LETTER-{ltr}",
            "steps": [f"Detected fingerspelled letter '{ltr}' via MediaPipe + CNN."],
            "recommended_links": [
                {"label": "Live Sign Detection", "url": "/detection"},
                {"label": "Live Conversation", "url": "/conversation"},
            ],
        }

    # 1. Practice test / quiz request
    if any(k in q_lower for k in ["practice test", "quiz", "challenge", "test me"]):
        return {
            "reply": (
                "Let's test your ISL skills! Start with the Daily Challenge: ISL Basics in Tests & Challenges, "
                "or practice live hand signs right here with the camera."
            ),
            "assistant_state": "Celebrating",
            "matched_sign_key": "hello",
            "isl_gloss": "HELLO • PRACTICE",
            "steps": ["Raise dominant hand cleanly into view and hold each gesture steady."],
            "recommended_links": [
                {"label": "Take Daily Challenge", "url": "/challenges"},
                {"label": "Live Sign Detection", "url": "/detection"},
            ],
        }

    # 2. Natural human conversational intents (small talk, identity, feelings, affirmations)
    if conversational:
        if re.fullmatch(r"(hi|hey|hello|namaste|good morning|good afternoon|good evening|hii+|helo+)[!.?]*", q_lower):
            key = "namaste" if "namaste" in q_lower else "hello"
            return {
                "reply": (
                    "Hello! So glad to chat with you! How are you doing today? "
                    "You can sign letters to me, tell me your name, or ask how to sign words like Water, Help, or Thank You."
                ),
                "assistant_state": "Greeting",
                "matched_sign_key": key,
                "isl_gloss": "HELLO • YOU HOW?",
                "steps": ["Open palm waved softly near shoulder, followed by a friendly nod."],
                "recommended_links": [
                    {"label": "Browse Vocabulary", "url": "/vocabulary"},
                    {"label": "Learn Sentences", "url": "/sentences"},
                ],
            }

        if any(p in q_lower for p in ["who are you", "what is your name", "your name", "what can you do"]):
            return {
                "reply": (
                    "I am your SignSpeak AI Tutor & conversation partner! I read your live hand signs using MediaPipe & CNN, "
                    "chat naturally with you, and teach verified Indian Sign Language words and sentences."
                ),
                "assistant_state": "Explaining",
                "matched_sign_key": "hello",
                "isl_gloss": "NAME ME SIGNSPEAK",
                "steps": ["Point softly to self ('ME'), then finger-spell or greet ('HELLO')."],
                "recommended_links": [{"label": "Browse Learning Academy", "url": "/academy"}],
            }

        name_match = re.search(r"\b(?:my name is|i am called|i'm|im)\s+([a-zA-Z]{2,20})\b", q_lower)
        if name_match and name_match.group(1) not in {"fine", "good", "okay", "ok", "happy", "great", "hungry", "tired"}:
            pname = name_match.group(1).title()
            return {
                "reply": (
                    f"Nice to meet you, {pname}! In natural ISL grammar, we introduce ourselves as 'NAME ME {pname.upper()}'. "
                    "How can we communicate or learn together today?"
                ),
                "assistant_state": "Smiling",
                "matched_sign_key": "friend",
                "isl_gloss": f"NAME ME {pname.upper()}",
                "steps": ["Sign NAME (two fingers tapping), point to chest (ME), then fingerspell your name."],
                "recommended_links": [{"label": "Open Sentence Learning", "url": "/sentences"}],
            }

        if any(p in q_lower for p in ["i am fine", "i'm fine", "doing good", "i am good", "all good", "great", "happy"]) or re.fullmatch(r"(fine|good|ok|okay|yes|yeah|yep|sure|cool|awesome|nice)[!.?]*", q_lower):
            return {
                "reply": (
                    "That's wonderful to hear! Would you like to practice everyday ISL signs like Thank You, Water, "
                    "School, or Family, or keep chatting in sign language?"
                ),
                "assistant_state": "Celebrating",
                "matched_sign_key": "thank_you",
                "isl_gloss": "GOOD • HAPPY",
                "steps": ["Warm smile with relaxed open palms or gentle nod."],
                "recommended_links": [{"label": "Explore Vocabulary", "url": "/vocabulary"}],
            }

        if re.fullmatch(r"(bye|goodbye|see you|take care)[!.?]*", q_lower):
            return {
                "reply": "Goodbye! It was great conversing with you today—come back anytime!",
                "assistant_state": "Wave",
                "matched_sign_key": "goodbye",
                "isl_gloss": "GOODBYE • FRIEND",
                "steps": ["Open palm facing forward with gentle closing wave."],
                "recommended_links": [{"label": "Browse Learning Academy", "url": "/academy"}],
            }

    # 3. Grammar / ISL structure question
    if any(k in q_lower for k in ["grammar", "syntax", "order", "word order", "difference"]):
        return {
            "reply": (
                "Indian Sign Language (ISL) uses its own visual-manual grammar—most often Topic-Comment or "
                "Subject-Object-Verb (SOV) order (for example, 'I WATER WANT' instead of 'I want some water'). "
                "Wh-questions like WHAT or WHERE appear at the end of a clause, and Non-Manual Markers such as "
                "raised eyebrows carry grammatical meaning."
            ),
            "assistant_state": "Explaining",
            "matched_sign_key": "water",
            "isl_gloss": "I WATER WANT",
            "steps": ["Establish topic/subject first, then object, then action or Wh-question at the end."],
            "recommended_links": [{"label": "Open Sentence Learning", "url": "/sentences"}],
        }

    # 4. Greeting / beginner lesson bundle
    if "greeting" in q_lower or "basic" in q_lower:
        greetings = [v for v in vocab_rows if v["category"].lower() == "greetings"]
        names = ", ".join(v["word"] for v in greetings)
        return {
            "reply": (
                f"In our verified ISL Greetings module, you can learn: {names}. "
                "To sign HELLO, raise your open dominant hand to shoulder height and wave gently; "
                "for NAMASTE, bring both open palms together at chest height with a slight nod."
            ),
            "assistant_state": "Explaining",
            "matched_sign_key": "hello",
            "isl_gloss": "HELLO • NAMASTE",
            "steps": [
                "HELLO: Open dominant hand near shoulder/forehead with gentle wave.",
                "NAMASTE: Both open palms pressed together gently at chest height.",
            ],
            "recommended_links": [
                {"label": "Open ISL Greetings Lesson", "url": "/academy"},
                {"label": "Browse Vocabulary", "url": "/vocabulary"},
            ],
        }

    # 5. Exact/partial match in verified ISL sentences
    for s in sentence_rows:
        s_clean = re.sub(r"[^a-z0-9 ]+", "", s["english_text"].lower())
        if s_clean in q_lower or (len(q_lower) >= 4 and q_lower in s_clean):
            seq_keys = json.loads(s["sequence_keys_json"]) if s["sequence_keys_json"] else ["hello"]
            steps = json.loads(s["steps_json"]) if s.get("steps_json") else []
            return {
                "reply": (
                    f"Verified ISL Sentence for '{s['english_text']}': ISL Gloss is '{s['isl_gloss']}'. "
                    f"{s['explanation']} Grammar note: {s['grammar_note']}"
                ),
                "assistant_state": "Explaining",
                "matched_sign_key": seq_keys[0],
                "matched_sequence": seq_keys,
                "isl_gloss": s["isl_gloss"],
                "steps": steps,
                "recommended_links": [{"label": "Open Sentence Learning", "url": "/sentences"}],
            }

    # 6. Match in verified ISL vocabulary using whole-word boundaries
    best_vocab = None
    for v in vocab_rows:
        w_lower = v["word"].lower()
        if re.search(rf"\b{re.escape(w_lower)}\b", q_lower):
            best_vocab = v
            break

    if best_vocab:
        steps = json.loads(best_vocab["steps_json"])
        step_str = " ".join(f"{i+1}) {st}" for i, st in enumerate(steps))
        prefix = "I understood your sign! " if conversational else ""
        return {
            "reply": (
                f"{prefix}Verified ISL sign for '{best_vocab['word']}' (Gloss: {best_vocab['isl_gloss']}, "
                f"Category: {best_vocab['category']}): {best_vocab['explanation']} Steps: {step_str}"
            ),
            "assistant_state": "Explaining" if not conversational else "Smiling",
            "matched_sign_key": best_vocab["animation_key"],
            "isl_gloss": best_vocab["isl_gloss"],
            "steps": steps,
            "recommended_links": [
                {"label": "Live Conversation", "url": "/conversation"},
                {"label": "Open Vocabulary Library", "url": "/vocabulary"},
            ],
        }

    # 7. Alphabet letter query (A-Z)
    letter_match = re.search(r"\b(?:letter|sign|alphabet)\s+([a-z])\b", q_lower)
    if letter_match:
        ltr = letter_match.group(1).upper()
        return {
            "reply": (
                f"Alphabet '{ltr}' is recognized immediately by our 26-class CNN detector when you show the handshape "
                "to the camera. Hold your hand steady inside the camera frame at shoulder-to-chest height!"
            ),
            "assistant_state": "Explaining",
            "matched_sign_key": ltr,
            "isl_gloss": f"LETTER-{ltr}",
            "steps": [f"Form '{ltr}' handshape cleanly in front of the camera for instant recognition."],
            "recommended_links": [{"label": "Live Sign Detection", "url": "/detection"}],
        }

    # 8. Conversational natural fallback vs explicit sign-lookup honesty check
    explicit_sign_query = any(k in q_lower for k in ["how do i sign", "what is the sign", "sign for", "teach me"])
    if conversational and not explicit_sign_query:
        # Handle short fingerspelled buffers or general casual conversation naturally
        if re.fullmatch(r"[A-Za-z]{2,8}", q_normalized):
            spelled = q_normalized.upper()
            return {
                "reply": (
                    f"I read your signed letters '{spelled}'! If you meant a full word or question, finish spelling it or "
                    "try a phrase like Hello, Help, Water, Thanks, or type a question anytime."
                ),
                "assistant_state": "Listening",
                "matched_sign_key": spelled[0],
                "isl_gloss": " ".join(spelled),
                "steps": [f"Fingerspelled '{spelled}' via live hand recognition."],
                "recommended_links": [{"label": "Explore Vocabulary", "url": "/vocabulary"}],
            }
        return {
            "reply": (
                f"I hear you: \"{q_clean}\"! I'm here to chat and practice sign language with you in real time. "
                "Ask me how you are, introduce yourself ('My name is ...'), or ask me how to sign any ISL word like Hello, Water, Help, Family, or School!"
            ),
            "assistant_state": "Talking",
            "matched_sign_key": "hello",
            "isl_gloss": "CONVERSATION • READY",
            "steps": ["Sign letters smoothly toward the camera or use text/voice to keep talking."],
            "recommended_links": [{"label": "Browse Vocabulary", "url": "/vocabulary"}],
        }

    return {
        "reply": (
            "I do not have a verified ISL demonstration for that exact phrase in my current database yet—I never "
            "invent signs. You can browse all verified signs in Vocabulary & Sentence Learning, or ask me about "
            "greetings (Hello, Namaste, Thank You, Please, Sorry), Water, Help, Family, School, Hospital, Food, or ISL grammar."
        ),
        "assistant_state": "Thinking",
        "matched_sign_key": None,
        "isl_gloss": "",
        "steps": [],
        "recommended_links": [
            {"label": "Browse Learning Academy", "url": "/academy"},
            {"label": "Explore Vocabulary", "url": "/vocabulary"},
        ],
    }


@tutor_bp.route("/tutor", methods=["GET"])
@login_required
def tutor_page():
    return render_template("tutor.html", user_name=session.get("user_name", "User"))


@tutor_bp.route("/api/tutor/ask", methods=["POST"])
@login_required
def api_tutor_ask():
    user_id = int(session["user_id"])
    payload = request.get_json(silent=True) or {}
    question = str(payload.get("question", "")).strip()
    conversational = bool(payload.get("conversational", False))

    if not question:
        return jsonify({"success": False, "error": "Please enter or sign a question for the AI Tutor."}), 400

    try:
        with get_db_cursor() as cursor:
            result = build_tutor_reply(cursor, question, conversational=conversational)
        log_user_activity(user_id, "TUTOR_ASK")
        return jsonify({"success": True, **result}), 200
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500
