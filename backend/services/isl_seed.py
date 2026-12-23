"""Verified Indian Sign Language (ISL) curriculum, vocabulary, sentences, and quiz seed data."""

from __future__ import annotations

import json
import logging

from backend.database.connection import get_db_cursor

logger = logging.getLogger(__name__)


COURSES_DATA = [
    (
        "isl-beginner",
        "Beginner ISL Foundations",
        "Beginner",
        "Core Indian Sign Language introduction, fingerspelling, numbers, greetings, and polite expressions.",
        1,
    ),
    (
        "isl-intermediate",
        "Intermediate Everyday ISL",
        "Intermediate",
        "Practical ISL vocabulary covering family, food, education, travel, daily routines, and common questions.",
        2,
    ),
    (
        "isl-advanced",
        "Advanced ISL Grammar & Conversations",
        "Advanced",
        "Topic-Comment and SOV ISL sentence structures, non-manual markers, and real-world communication.",
        3,
    ),
]


LESSONS_DATA = [
    (
        "isl-beginner",
        "intro-to-isl",
        "Introduction to Indian Sign Language (ISL)",
        "Beginner",
        "Introduction",
        "Indian Sign Language (ISL) is a visual-manual language with its own syntax (Topic-Comment / SOV) and Non-Manual Markers such as facial expressions, eyebrow raises, and head tilts.",
        [
            "Understand how ISL differs from spoken English word order",
            "Learn the role of signing space and facial expressions",
            "Perform the verified INCLUDE ISL Hello greeting",
        ],
        [
            "Watch the verified INCLUDE ISL demonstration video closely.",
            "Keep your upper body centered in the signing space.",
            "Raise your open dominant hand clearly with warm eye contact.",
        ],
        "hello",
        1,
    ),
    (
        "isl-beginner",
        "isl-alphabet-az",
        "Alphabet A–Z & Manual Fingerspelling",
        "Beginner",
        "Alphabet",
        "Fingerspelling is used for proper nouns and names. Our live CNN detector preserves 26-class A–Z alphabet recognition.",
        [
            "Distinguish clear finger extension and curl across alphabet shapes",
            "Practice steady hand positioning in the signing box",
            "Spell names cleanly letter by letter",
        ],
        [
            "Hold your dominant hand steady at shoulder-to-chest height.",
            "Form crisp shapes (e.g., A, B, L, V, Y) and pause briefly between letters.",
            "Use the Live Detection (CNN) or AI Practice Teacher to verify.",
        ],
        "hello",
        2,
    ),
    (
        "isl-beginner",
        "isl-greetings",
        "Greetings: Hello & Goodbye",
        "Beginner",
        "Greetings",
        "Verified INCLUDE and ISLRTC Dictionary greetings combining hand movement with friendly facial expressions.",
        [
            "Perform HELLO following the verified INCLUDE clip",
            "Perform GOODBYE following the verified ISLRTC dictionary clip",
            "Maintain natural eye contact and expression",
        ],
        [
            "HELLO: Watch the verified INCLUDE demonstration and mirror hand height and wrist posture.",
            "GOODBYE: Follow the verified ISLRTC dictionary clip smoothly.",
        ],
        "hello",
        3,
    ),
    (
        "isl-beginner",
        "isl-basic-expressions",
        "Basic Courtesies: Thank You, Please & Sorry",
        "Beginner",
        "Basic Expressions",
        "Essential polite ISL expressions demonstrated using verified INCLUDE, CISLR, and ISLRTC dictionary clips.",
        [
            "Perform THANK YOU (verified INCLUDE clip)",
            "Perform PLEASE (verified CISLR clip)",
            "Perform SORRY (verified ISLRTC dictionary clip)",
        ],
        [
            "THANK YOU: Follow the verified INCLUDE video movement smoothly.",
            "PLEASE: Follow the verified CISLR video posture.",
            "SORRY: Notice both palms together near chin with apologetic expression in the verified ISLRTC clip.",
        ],
        "thank_you",
        4,
    ),
    (
        "isl-intermediate",
        "isl-family",
        "Family & Friends",
        "Intermediate",
        "Family",
        "Verified CISLR & INCLUDE ISL signs for MOTHER, FATHER, and FRIEND.",
        [
            "Perform MOTHER and FATHER using verified CISLR clips",
            "Perform FRIEND using the verified INCLUDE clip",
            "Combine signs with pronouns YOU and ME",
        ],
        [
            "Study MOTHER and FATHER in Vocabulary or click Watch Verified Video.",
            "Practice FRIEND with both hands clearly visible.",
        ],
        "mother",
        1,
    ),
    (
        "isl-intermediate",
        "isl-food-water",
        "Food, Water, Eat & Drink",
        "Intermediate",
        "Food",
        "Core survival ISL vocabulary backed by verified CISLR clips for WATER, FOOD, EAT, and DRINK.",
        [
            "Perform WATER, FOOD, EAT, and DRINK accurately",
            "Understand ISL SOV word order: ME WATER DRINK",
        ],
        [
            "Watch the verified CISLR demonstration for WATER.",
            "Compare EAT and FOOD handshapes in the verified videos.",
        ],
        "water",
        2,
    ),
    (
        "isl-intermediate",
        "isl-education",
        "Education: School & Teacher",
        "Intermediate",
        "Education",
        "Communicate in academic settings with verified INCLUDE & CISLR signs for SCHOOL and TEACHER.",
        [
            "Sign SCHOOL (verified INCLUDE) and TEACHER (verified CISLR)",
            "Pair topic nouns with action signs",
        ],
        [
            "Watch the verified INCLUDE clip for SCHOOL.",
            "Practice TEACHER following the verified CISLR video.",
        ],
        "school",
        3,
    ),
    (
        "isl-intermediate",
        "isl-travel",
        "Travel & Places: Home, Hospital & Go",
        "Intermediate",
        "Travel",
        "Navigate daily locations using verified CISLR & INCLUDE clips for HOME, HOSPITAL, and GO.",
        [
            "Sign HOME and GO (verified CISLR)",
            "Sign HOSPITAL (verified INCLUDE)",
        ],
        [
            "Observe two-handed roof alignment in the verified HOME clip.",
            "Observe directional hand movement in GO.",
        ],
        "home",
        4,
    ),
    (
        "isl-intermediate",
        "isl-common-questions",
        "Common Questions: What & Where",
        "Intermediate",
        "Common Questions",
        "Wh-questions in ISL (WHAT, WHERE) typically appear at the end of the clause with questioning non-manual markers.",
        [
            "Place WHAT and WHERE at the end of ISL clauses",
            "Observe facial expressions in verified CISLR clips",
        ],
        [
            "Watch the verified CISLR video for WHAT and WHERE.",
            "Notice the questioning eyebrow posture.",
        ],
        "what",
        5,
    ),
    (
        "isl-advanced",
        "isl-complete-sentences",
        "Complete ISL Sentences & SOV Syntax",
        "Advanced",
        "Complete Sentences",
        "Combine verified ISL vocabulary signs using natural Topic-Comment and SOV grammar without English helper verbs ('is', 'am', 'are').",
        [
            "Chain verified signs in ISL SOV order (e.g., ME HELP)",
            "Combine YOU + HELP + THANK YOU smoothly",
        ],
        [
            "Watch each verified sign in sequence on Sentence Learning.",
            "Maintain consistent transition speed and facial expressions.",
        ],
        "help",
        1,
    ),
    (
        "isl-advanced",
        "isl-practical-help",
        "Practical Communication: Help & Healthcare",
        "Advanced",
        "Practical Communication",
        "Essential communication using verified CISLR & INCLUDE clips for HELP and HOSPITAL.",
        [
            "Sign HELP and HOSPITAL clearly",
            "Use earnest facial expression to convey urgency",
        ],
        [
            "Watch the verified CISLR HELP demonstration.",
            "Practice steady two-handed alignment.",
        ],
        "help",
        2,
    ),
]


VOCABULARY_DATA = [
    ("Hello", "Greetings", "Beginner", "Standard ISL greeting", "HELLO",
     "Verified AI4Bharat INCLUDE ISL sign for Hello: open dominant hand raised cleanly at head/shoulder height.",
     ["Watch the verified INCLUDE clip above.", "Raise dominant open hand to shoulder/head height with fingers together.", "Maintain warm eye contact."],
     "hello", 1),
    ("Goodbye", "Greetings", "Beginner", "Parting farewell greeting", "GOODBYE",
     "Verified ISLRTC Dictionary sign for Goodbye / Bye.",
     ["Watch the verified ISLRTC Dictionary clip.", "Keep hand clearly visible in upper signing space."],
     "goodbye", 0),
    ("Thank You", "Greetings", "Beginner", "Expressing gratitude", "THANK-YOU",
     "Verified AI4Bharat INCLUDE ISL sign for Thank You.",
     ["Watch the verified INCLUDE clip.", "Move flat hand cleanly forward from chin/face region."],
     "thank_you", 0),
    ("Please", "Greetings", "Beginner", "Polite request", "PLEASE",
     "Verified CISLR ISL sign for Please.",
     ["Watch the verified CISLR clip carefully.", "Follow the exact handshape and orientation shown."],
     "please", 0),
    ("Sorry", "Emotions", "Beginner", "Apology / regret", "SORRY",
     "Verified ISLRTC Dictionary ISL sign for Sorry: palms pressed together near chin with apologetic expression.",
     ["Watch the verified ISLRTC clip.", "Bring palms together cleanly near chin/chest with an apologetic expression."],
     "sorry", 0),
    ("Help", "Daily communication", "Beginner", "Assistance / support", "HELP",
     "Verified CISLR ISL sign for Help.",
     ["Watch the verified CISLR clip.", "Keep both hands visible and centered."],
     "help", 0),
    ("Water", "Food", "Beginner", "Drinking water", "WATER",
     "Verified CISLR ISL sign for Water.",
     ["Watch the verified CISLR clip.", "Mirror the handshape near mouth/chin height."],
     "water", 0),
    ("Food", "Food", "Beginner", "Meal / food", "FOOD",
     "Verified CISLR ISL sign for Food.",
     ["Watch the verified CISLR clip.", "Bring fingertips cleanly toward mouth."],
     "food", 0),
    ("Eat", "Food", "Beginner", "Action of eating", "EAT",
     "Verified CISLR ISL sign for Eat.",
     ["Watch the verified CISLR clip.", "Follow the exact hand trajectory toward mouth."],
     "eat", 0),
    ("Drink", "Food", "Beginner", "Action of drinking", "DRINK",
     "Verified CISLR ISL sign for Drink.",
     ["Watch the verified CISLR clip.", "Tilt dominant hand cleanly as shown."],
     "drink", 0),
    ("Friend", "Family", "Beginner", "Companion / friend", "FRIEND",
     "Verified AI4Bharat INCLUDE ISL sign for Friend.",
     ["Watch the verified INCLUDE clip.", "Join both hands cleanly as demonstrated."],
     "friend", 0),
    ("Mother", "Family", "Beginner", "Mom / female parent", "MOTHER",
     "Verified CISLR ISL sign for Mother.",
     ["Watch the verified CISLR clip.", "Mirror the exact facial marker and handshape."],
     "mother", 0),
    ("Father", "Family", "Beginner", "Dad / male parent", "FATHER",
     "Verified CISLR ISL sign for Father.",
     ["Watch the verified CISLR clip.", "Mirror the temple/head gesture cleanly."],
     "father", 0),
    ("School", "Education", "Beginner", "School / place of study", "SCHOOL",
     "Verified AI4Bharat INCLUDE ISL sign for School.",
     ["Watch the verified INCLUDE clip.", "Follow the two-handed movement cleanly."],
     "school", 0),
    ("Teacher", "Education", "Intermediate", "Educator / instructor", "TEACHER",
     "Verified CISLR ISL sign for Teacher.",
     ["Watch the verified CISLR clip.", "Perform the sign steadily in upper chest space."],
     "teacher", 0),
    ("Hospital", "Healthcare", "Intermediate", "Clinic / medical center", "HOSPITAL",
     "Verified AI4Bharat INCLUDE ISL sign for Hospital.",
     ["Watch the verified INCLUDE clip.", "Mirror the cross/arm gesture accurately."],
     "hospital", 0),
    ("Home", "Travel", "Beginner", "House / residence", "HOME",
     "Verified CISLR ISL sign for Home.",
     ["Watch the verified CISLR clip.", "Form the two-handed roof gesture cleanly."],
     "home", 0),
    ("Go", "Travel", "Intermediate", "Move / go toward place", "GO",
     "Verified CISLR ISL sign for Go.",
     ["Watch the verified CISLR clip.", "Move hand smoothly outward from body."],
     "go", 0),
    ("What", "Daily communication", "Beginner", "Question word WHAT", "WHAT",
     "Verified CISLR ISL sign for What (placed at end of ISL Wh-questions).",
     ["Watch the verified CISLR clip.", "Pair with questioning eyebrow expression."],
     "what", 0),
    ("Where", "Travel", "Intermediate", "Question word WHERE", "WHERE",
     "Verified CISLR ISL sign for Where.",
     ["Watch the verified CISLR clip.", "Pair with questioning eyebrow expression."],
     "where", 0),
    ("You", "Daily communication", "Beginner", "Second-person pronoun YOU", "YOU",
     "Verified CISLR ISL sign for You.",
     ["Watch the verified CISLR clip.", "Point steadily toward the listener."],
     "you", 0),
    ("Me", "Daily communication", "Beginner", "First-person pronoun ME / MYSELF", "ME",
     "Verified ISLRTC Dictionary ISL sign for Me / Myself.",
     ["Watch the verified ISLRTC Dictionary clip.", "Point/tap gently toward chest."],
     "me", 0),
]


SENTENCES_DATA = [
    (
        "hello-friend",
        "Hello, friend!",
        "HELLO FRIEND",
        "Combines verified INCLUDE signs HELLO + FRIEND directly without English filler words.",
        "Sign HELLO (INCLUDE), then transition directly to FRIEND (INCLUDE).",
        ["Watch HELLO in the verified INCLUDE clip.", "Transition cleanly into FRIEND."],
        ["hello", "friend"],
        "hello",
        "Beginner",
    ),
    (
        "thank-you-for-helping-me",
        "Thank you for helping me.",
        "YOU HELP THANK-YOU",
        "Uses verified ISL signs YOU (CISLR) + HELP (CISLR) + THANK YOU (INCLUDE); drops preposition 'for'.",
        "Establish YOU, sign HELP, and close with THANK YOU.",
        ["Sign YOU.", "Sign HELP.", "Close warmly with THANK YOU."],
        ["you", "help", "thank_you"],
        "thank_you",
        "Intermediate",
    ),
    (
        "i-need-help",
        "Please help me.",
        "PLEASE HELP ME",
        "Combines verified CISLR/ISLRTC signs PLEASE + HELP + ME with earnest facial expression.",
        "Sign PLEASE (CISLR), HELP (CISLR), and ME (ISLRTC).",
        ["Sign PLEASE.", "Sign HELP.", "Sign ME toward chest."],
        ["please", "help", "me"],
        "help",
        "Beginner",
    ),
    (
        "where-are-you-going",
        "Where are you going?",
        "YOU GO WHERE?",
        "ISL uses Subject-Verb-Wh order ('YOU GO WHERE') with questioning facial expression on WHERE.",
        "Combine verified CISLR signs YOU + GO + WHERE.",
        ["Sign YOU.", "Sign GO.", "Sign WHERE with questioning eyebrows."],
        ["you", "go", "where"],
        "where",
        "Intermediate",
    ),
    (
        "what-is-that",
        "What do you want?",
        "YOU WHAT?",
        "ISL places Wh-question word WHAT at the end of the clause with raised/furrowed eyebrows.",
        "Sign YOU (CISLR) followed by WHAT (CISLR).",
        ["Point YOU.", "Sign WHAT with questioning expression."],
        ["you", "what"],
        "what",
        "Beginner",
    ),
    (
        "i-want-some-water",
        "Me drink water.",
        "ME WATER DRINK",
        "Follows ISL SOV syntax ('ME WATER DRINK') using verified ISLRTC & CISLR clips.",
        "Sign ME (ISLRTC), WATER (CISLR), and DRINK (CISLR).",
        ["Sign ME.", "Sign WATER.", "Sign DRINK."],
        ["me", "water", "drink"],
        "water",
        "Intermediate",
    ),
    (
        "eat-food-home",
        "Eat food at home.",
        "HOME FOOD EAT",
        "Establishes location topic HOME first, then object FOOD, then verb EAT.",
        "Chain verified CISLR signs HOME + FOOD + EAT.",
        ["Sign HOME.", "Sign FOOD.", "Sign EAT."],
        ["home", "food", "eat"],
        "home",
        "Intermediate",
    ),
    (
        "go-school",
        "You go to school.",
        "YOU SCHOOL GO",
        "Follows ISL Subject-Location-Verb order ('YOU SCHOOL GO'); omits preposition 'to'.",
        "Chain verified signs YOU (CISLR) + SCHOOL (INCLUDE) + GO (CISLR).",
        ["Sign YOU.", "Sign SCHOOL.", "Sign GO."],
        ["you", "school", "go"],
        "school",
        "Intermediate",
    ),
    (
        "sorry-teacher",
        "Sorry, teacher.",
        "TEACHER SORRY",
        "Addresses the person first (TEACHER) followed by the apology SORRY with apologetic facial expression.",
        "Chain verified CISLR TEACHER + ISLRTC SORRY.",
        ["Sign TEACHER.", "Sign SORRY with apologetic eyebrows."],
        ["teacher", "sorry"],
        "sorry",
        "Beginner",
    ),
    (
        "go-hospital-help",
        "Go to hospital for help.",
        "HOSPITAL GO HELP",
        "Topic-first emergency phrasing chaining verified INCLUDE HOSPITAL + CISLR GO + CISLR HELP.",
        "Chain verified signs HOSPITAL + GO + HELP.",
        ["Sign HOSPITAL.", "Sign GO.", "Sign HELP."],
        ["hospital", "go", "help"],
        "hospital",
        "Intermediate",
    ),
]


ACHIEVEMENTS_DATA = [
    ("first_sign", "First Sign Recognized", "Complete your first real-time sign recognition.", "sparkles", 0),
    ("first_lesson", "ISL Explorer", "Complete your first Learning Academy lesson.", "book", 25),
    ("vocab_builder", "Vocabulary Builder", "Learn or bookmark 5+ ISL vocabulary signs.", "layers", 50),
    ("practice_pro", "Practice Champion", "Complete 3+ AI Practice Teacher sessions.", "target", 75),
    ("quiz_master", "Quiz Challenger", "Complete your first ISL quiz or daily challenge.", "trophy", 100),
]


QUIZZES_DATA = [
    (
        "daily-isl-basics",
        "Daily Challenge: ISL Basics",
        "identify_sign",
        "Beginner",
        50,
        1,
        [
            {
                "id": "q1",
                "type": "identify_sign",
                "prompt": "Watch the verified INCLUDE ISL video demonstration. Which greeting is shown?",
                "sign_key": "hello",
                "options": ["Hello", "Sorry", "Water", "Hospital"],
                "answer": "Hello",
                "explanation": "The verified INCLUDE clip demonstrates HELLO.",
            },
            {
                "id": "q2",
                "type": "select_meaning",
                "prompt": "Watch the verified ISLRTC Dictionary clip for this expression. What does it mean?",
                "sign_key": "sorry",
                "options": ["Thank You", "Sorry", "School", "Home"],
                "answer": "Sorry",
                "explanation": "The verified ISLRTC Dictionary clip shows both palms together near chin for SORRY.",
            },
            {
                "id": "q3",
                "type": "complete_sentence",
                "prompt": "In natural ISL SOV/Topic-Comment grammar, how is 'You go to school' structured?",
                "sign_key": "school",
                "options": ["YOU SCHOOL GO", "YOU ARE GOING TO THE SCHOOL", "GO TO SCHOOL YOU", "IS SCHOOL GO"],
                "answer": "YOU SCHOOL GO",
                "explanation": "ISL uses SOV word order ('YOU SCHOOL GO') and omits 'to' and 'are'.",
            },
        ],
    ),
    (
        "isl-meaning-challenge",
        "Select the Correct ISL Meaning",
        "select_meaning",
        "Beginner",
        40,
        0,
        [
            {
                "id": "m1",
                "type": "select_meaning",
                "prompt": "Watch the verified INCLUDE sign clip. What gratitude phrase does it represent?",
                "sign_key": "thank_you",
                "options": ["Please", "Thank You", "Home", "Go"],
                "answer": "Thank You",
                "explanation": "The verified INCLUDE clip demonstrates THANK YOU.",
            },
            {
                "id": "m2",
                "type": "select_meaning",
                "prompt": "Watch the verified CISLR clip. Which word is demonstrated?",
                "sign_key": "help",
                "options": ["Teacher", "Help", "Eat", "Drink"],
                "answer": "Help",
                "explanation": "The verified CISLR clip demonstrates HELP.",
            },
            {
                "id": "m3",
                "type": "select_meaning",
                "prompt": "Watch the verified INCLUDE clip for this location:",
                "sign_key": "hospital",
                "options": ["Hospital", "Water", "Friend", "Mother"],
                "answer": "Hospital",
                "explanation": "The verified INCLUDE clip demonstrates HOSPITAL.",
            },
        ],
    ),
    (
        "isl-match-demo-quiz",
        "Match Words with Verified ISL Videos",
        "match_demo",
        "Intermediate",
        60,
        0,
        [
            {
                "id": "d1",
                "type": "match_demo",
                "prompt": "Watch the verified CISLR ISL demonstration. Match it to the correct word:",
                "sign_key": "water",
                "options": ["Water", "School", "Father", "Sorry"],
                "answer": "Water",
                "explanation": "The verified CISLR clip demonstrates WATER.",
            },
            {
                "id": "d2",
                "type": "match_demo",
                "prompt": "Watch the verified CISLR ISL demonstration for this place:",
                "sign_key": "home",
                "options": ["Hospital", "Home", "Thank You", "Please"],
                "answer": "Home",
                "explanation": "The verified CISLR clip demonstrates HOME.",
            },
            {
                "id": "d3",
                "type": "match_demo",
                "prompt": "Watch the verified INCLUDE ISL demonstration for this relationship:",
                "sign_key": "friend",
                "options": ["Friend", "Go", "Drink", "What"],
                "answer": "Friend",
                "explanation": "The verified INCLUDE clip demonstrates FRIEND.",
            },
        ],
    ),
    (
        "isl-sentence-completion",
        "Complete the ISL Sentence",
        "complete_sentence",
        "Intermediate",
        60,
        0,
        [
            {
                "id": "s1",
                "type": "complete_sentence",
                "prompt": "Complete the natural ISL equivalent of 'Where are you going?': YOU GO ____?",
                "sign_key": "where",
                "options": ["WHERE", "ARE", "TO", "FOR"],
                "answer": "WHERE",
                "explanation": "ISL places WHERE at the end of the clause with a questioning facial expression.",
            },
            {
                "id": "s2",
                "type": "complete_sentence",
                "prompt": "Complete the natural ISL SOV clause 'Me drink water': ME WATER ____",
                "sign_key": "drink",
                "options": ["DRINK", "AM DRINK", "THE", "TO"],
                "answer": "DRINK",
                "explanation": "In SOV order, the verb DRINK comes after the object WATER.",
            },
        ],
    ),
    (
        "isl-perform-sign-challenge",
        "Perform a Sign (Webcam Challenge)",
        "perform_sign",
        "Beginner",
        75,
        0,
        [
            {
                "id": "p1",
                "type": "perform_sign",
                "prompt": "Use your webcam in the Practice Challenge to sign alphabet letter 'A' (or 'B', 'L')!",
                "sign_key": "A",
                "target_label": "A",
                "options": ["Verified via Webcam CNN"],
                "answer": "A",
                "explanation": "Evaluated using real MediaPipe + CNN sign recognition.",
            }
        ],
    ),
]


VIDEO_LIBRARY_ENTRIES = [
    ("hello", "ISL: Hello (AI4Bharat INCLUDE)", "/static/videos/hello.mp4", "", 2.5, "Verified AI4Bharat INCLUDE ISL video (CC-BY-4.0)"),
    ("goodbye", "ISL: Goodbye (ISLRTC Dictionary)", "/static/videos/goodbye.mp4", "", 3.0, "Verified ISLRTC Dictionary ISL video"),
    ("thank_you", "ISL: Thank You (AI4Bharat INCLUDE)", "/static/videos/thank_you.mp4", "", 2.5, "Verified AI4Bharat INCLUDE ISL video (CC-BY-4.0)"),
    ("please", "ISL: Please (CISLR)", "/static/videos/please.mp4", "", 3.0, "Verified CISLR ISL video"),
    ("sorry", "ISL: Sorry (ISLRTC Dictionary)", "/static/videos/sorry.mp4", "", 4.0, "Verified ISLRTC Dictionary ISL video"),
    ("help", "ISL: Help (CISLR)", "/static/videos/help.mp4", "", 3.0, "Verified CISLR ISL video"),
    ("water", "ISL: Water (CISLR)", "/static/videos/water.mp4", "", 2.5, "Verified CISLR ISL video"),
    ("home", "ISL: Home (CISLR)", "/static/videos/home.mp4", "", 3.0, "Verified CISLR ISL video"),
    ("go", "ISL: Go (CISLR)", "/static/videos/go.mp4", "", 3.0, "Verified CISLR ISL video"),
    ("food", "ISL: Food (CISLR)", "/static/videos/food.mp4", "", 3.0, "Verified CISLR ISL video"),
    ("mother", "ISL: Mother (CISLR)", "/static/videos/mother.mp4", "", 3.0, "Verified CISLR ISL video"),
    ("father", "ISL: Father (CISLR)", "/static/videos/father.mp4", "", 3.0, "Verified CISLR ISL video"),
    ("school", "ISL: School (AI4Bharat INCLUDE)", "/static/videos/school.mp4", "", 3.0, "Verified AI4Bharat INCLUDE ISL video"),
    ("teacher", "ISL: Teacher (CISLR)", "/static/videos/teacher.mp4", "", 3.0, "Verified CISLR ISL video"),
    ("hospital", "ISL: Hospital (AI4Bharat INCLUDE)", "/static/videos/hospital.mp4", "", 3.0, "Verified AI4Bharat INCLUDE ISL video"),
    ("what", "ISL: What (CISLR)", "/static/videos/what.mp4", "", 2.5, "Verified CISLR ISL video"),
    ("where", "ISL: Where (CISLR)", "/static/videos/where.mp4", "", 2.5, "Verified CISLR ISL video"),
    ("friend", "ISL: Friend (AI4Bharat INCLUDE)", "/static/videos/friend.mp4", "", 3.0, "Verified AI4Bharat INCLUDE ISL video"),
    ("eat", "ISL: Eat (CISLR)", "/static/videos/eat.mp4", "", 2.5, "Verified CISLR ISL video"),
    ("drink", "ISL: Drink (CISLR)", "/static/videos/drink.mp4", "", 2.5, "Verified CISLR ISL video"),
    ("you", "ISL: You (CISLR)", "/static/videos/you.mp4", "", 2.5, "Verified CISLR ISL video"),
    ("me", "ISL: Me / Myself (ISLRTC Dictionary)", "/static/videos/me.mp4", "", 2.5, "Verified ISLRTC Dictionary ISL video"),
]


def seed_isl_content() -> None:
    """Idempotently populate verified ISL courses, lessons, vocabulary, sentences, quizzes, and videos."""
    with get_db_cursor(commit=True) as cursor:
        for slug, title, level, desc, sort_order in COURSES_DATA:
            cursor.execute(
                """
                INSERT INTO courses (slug, title, level, description, sort_order)
                VALUES (%s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    title = VALUES(title), level = VALUES(level),
                    description = VALUES(description), sort_order = VALUES(sort_order)
                """,
                (slug, title, level, desc, sort_order),
            )

        cursor.execute("SELECT id, slug FROM courses")
        course_ids = {row["slug"]: row["id"] for row in cursor.fetchall()}

        for sign_key, title, mp4_url, webm_url, duration_sec, notes in VIDEO_LIBRARY_ENTRIES:
            cursor.execute(
                """
                INSERT INTO sign_video_library (sign_key, title, language, mp4_url, webm_url, duration_sec, verified_notes)
                VALUES (%s, %s, 'ISL', %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    title = VALUES(title), mp4_url = VALUES(mp4_url),
                    webm_url = VALUES(webm_url), duration_sec = VALUES(duration_sec),
                    verified_notes = VALUES(verified_notes)
                """,
                (sign_key, title, mp4_url, webm_url, duration_sec, notes),
            )

        cursor.execute("SELECT sign_key, mp4_url, webm_url, duration_sec FROM sign_video_library")
        video_map = {row["sign_key"]: row for row in cursor.fetchall()}

        valid_lesson_slugs = [row[1] for row in LESSONS_DATA]
        for (
            course_slug, slug, title, level, category, explanation, objectives, steps, sign_key, sort_order,
        ) in LESSONS_DATA:
            course_id = course_ids[course_slug]
            cursor.execute(
                """
                INSERT INTO lessons (course_id, slug, title, level, category, explanation, objectives_json, steps_json, sign_key, sort_order)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    course_id = VALUES(course_id), title = VALUES(title), level = VALUES(level),
                    category = VALUES(category), explanation = VALUES(explanation),
                    objectives_json = VALUES(objectives_json), steps_json = VALUES(steps_json),
                    sign_key = VALUES(sign_key), sort_order = VALUES(sort_order)
                """,
                (course_id, slug, title, level, category, explanation, json.dumps(objectives), json.dumps(steps), sign_key, sort_order),
            )
            cursor.execute("SELECT id FROM lessons WHERE slug = %s", (slug,))
            lesson_row = cursor.fetchone()
            if lesson_row and sign_key in video_map:
                vid = video_map[sign_key]
                cursor.execute(
                    """
                    INSERT INTO lesson_videos (lesson_id, title, video_url, webm_url, duration_sec, verified_source)
                    VALUES (%s, %s, %s, %s, %s, 'AI4Bharat INCLUDE / CISLR / ISLRTC')
                    ON DUPLICATE KEY UPDATE
                        title = VALUES(title), video_url = VALUES(video_url),
                        webm_url = VALUES(webm_url), duration_sec = VALUES(duration_sec)
                    """,
                    (lesson_row["id"], title, vid["mp4_url"], vid["webm_url"], vid["duration_sec"]),
                )

        # Clean obsolete lesson slugs if curriculum changed
        placeholders = ",".join(["%s"] * len(valid_lesson_slugs))
        cursor.execute(f"DELETE FROM lessons WHERE slug NOT IN ({placeholders})", tuple(valid_lesson_slugs))

        valid_words = [row[0] for row in VOCABULARY_DATA]
        for (
            word, category, difficulty, isl_meaning, isl_gloss, explanation, steps, animation_key, is_wod,
        ) in VOCABULARY_DATA:
            vid_url = video_map[animation_key]["mp4_url"] if animation_key in video_map else None
            cursor.execute(
                """
                INSERT INTO sign_vocabulary (
                    word, category, difficulty, isl_meaning, isl_gloss,
                    explanation, steps_json, animation_key, video_url, is_word_of_day
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    category = VALUES(category), difficulty = VALUES(difficulty),
                    isl_meaning = VALUES(isl_meaning), isl_gloss = VALUES(isl_gloss),
                    explanation = VALUES(explanation), steps_json = VALUES(steps_json),
                    animation_key = VALUES(animation_key), video_url = VALUES(video_url),
                    is_word_of_day = VALUES(is_word_of_day)
                """,
                (word, category, difficulty, isl_meaning, isl_gloss, explanation, json.dumps(steps), animation_key, vid_url, is_wod),
            )
        placeholders = ",".join(["%s"] * len(valid_words))
        cursor.execute(f"DELETE FROM sign_vocabulary WHERE word NOT IN ({placeholders})", tuple(valid_words))

        valid_seq_slugs = [row[0] for row in SENTENCES_DATA]
        for (
            slug, english_text, isl_gloss, grammar_note, explanation, steps, seq_keys, video_key, difficulty,
        ) in SENTENCES_DATA:
            vid_url = video_map[video_key]["mp4_url"] if video_key in video_map else None
            cursor.execute(
                """
                INSERT INTO sign_sequences (
                    slug, english_text, isl_gloss, grammar_note, explanation,
                    steps_json, sequence_keys_json, video_url, difficulty
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    english_text = VALUES(english_text), isl_gloss = VALUES(isl_gloss),
                    grammar_note = VALUES(grammar_note), explanation = VALUES(explanation),
                    steps_json = VALUES(steps_json), sequence_keys_json = VALUES(sequence_keys_json),
                    video_url = VALUES(video_url), difficulty = VALUES(difficulty)
                """,
                (slug, english_text, isl_gloss, grammar_note, explanation, json.dumps(steps), json.dumps(seq_keys), vid_url, difficulty),
            )
        placeholders = ",".join(["%s"] * len(valid_seq_slugs))
        cursor.execute(f"DELETE FROM sign_sequences WHERE slug NOT IN ({placeholders})", tuple(valid_seq_slugs))

        for code, title, desc, icon, pts_req in ACHIEVEMENTS_DATA:
            cursor.execute(
                """
                INSERT INTO achievements (code, title, description, badge_icon, points_required)
                VALUES (%s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    title = VALUES(title), description = VALUES(description),
                    badge_icon = VALUES(badge_icon), points_required = VALUES(points_required)
                """,
                (code, title, desc, icon, pts_req),
            )

        for slug, title, quiz_type, difficulty, pts, is_daily, questions in QUIZZES_DATA:
            cursor.execute(
                """
                INSERT INTO quizzes (slug, title, quiz_type, difficulty, points_reward, is_daily, questions_json)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    title = VALUES(title), quiz_type = VALUES(quiz_type),
                    difficulty = VALUES(difficulty), points_reward = VALUES(points_reward),
                    is_daily = VALUES(is_daily), questions_json = VALUES(questions_json)
                """,
                (slug, title, quiz_type, difficulty, pts, is_daily, json.dumps(questions)),
            )

    logger.info("Verified INCLUDE/CISLR/ISLRTC ISL curriculum, vocabulary, sentences, and quizzes seeded.")
