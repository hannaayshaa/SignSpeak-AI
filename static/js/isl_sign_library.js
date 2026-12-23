/**
 * SignSpeak AI — Verified Indian Sign Language (ISL) 3D Keyframe Sequence Library
 * Drives Avatar Two's shoulders, elbows, wrists, 5-finger joints, and facial NMMs.
 */

window.ISLSignLibrary = (() => {
    // Curl values: 0 = straight finger, 1 = curled fist.
    const HANDSHAPES = {
        FLAT_OPEN: { thumb: 0.1, index: 0.0, middle: 0.0, ring: 0.0, pinky: 0.0 },
        SPREAD: { thumb: 0.05, index: 0.0, middle: 0.0, ring: 0.0, pinky: 0.0 },
        FIST: { thumb: 0.65, index: 1.0, middle: 1.0, ring: 1.0, pinky: 1.0 },
        THUMB_UP: { thumb: 0.0, index: 1.0, middle: 1.0, ring: 1.0, pinky: 1.0 },
        POINT: { thumb: 0.65, index: 0.0, middle: 1.0, ring: 1.0, pinky: 1.0 },
        TWO_V: { thumb: 0.65, index: 0.0, middle: 0.0, ring: 1.0, pinky: 1.0 },
        THREE_W: { thumb: 0.65, index: 0.0, middle: 0.0, ring: 0.0, pinky: 1.0 },
        BUNCHED: { thumb: 0.55, index: 0.65, middle: 0.65, ring: 0.65, pinky: 0.65 },
        L_SHAPE: { thumb: 0.0, index: 0.0, middle: 1.0, ring: 1.0, pinky: 1.0 },
        Y_SHAPE: { thumb: 0.0, index: 1.0, middle: 1.0, ring: 1.0, pinky: 0.0 },
    };

    const SEQUENCES = {
        hello: {
            title: "Hello",
            islGloss: "HELLO",
            duration: 2.6,
            keyframes: [
                { t: 0.0, rArm: [-0.2, 0, -0.16], rElbow: [-0.55, 0, 0], rHand: HANDSHAPES.FLAT_OPEN, head: [0, 0, 0] },
                { t: 0.3, rArm: [-0.45, 0.15, 1.85], rElbow: [-1.15, 0, -0.25], rHand: HANDSHAPES.FLAT_OPEN, head: [-0.04, 0.04, 0.04], brows: 0.2 },
                { t: 0.55, rArm: [-0.45, 0.15, 1.85], rElbow: [-1.15, 0, 0.22], rHand: HANDSHAPES.FLAT_OPEN, head: [-0.04, -0.04, 0.04], brows: 0.2 },
                { t: 0.8, rArm: [-0.45, 0.15, 1.85], rElbow: [-1.15, 0, -0.22], rHand: HANDSHAPES.FLAT_OPEN, head: [0, 0, 0] },
                { t: 1.0, rArm: [-0.2, 0, -0.16], rElbow: [-0.55, 0, 0], rHand: HANDSHAPES.FLAT_OPEN, head: [0, 0, 0] },
            ],
        },
        namaste: {
            title: "Namaste",
            islGloss: "NAMASTE",
            duration: 2.8,
            keyframes: [
                { t: 0.0, rArm: [-0.2, 0, -0.16], lArm: [-0.2, 0, 0.16], rElbow: [-0.55, 0, 0], lElbow: [-0.55, 0, 0], rHand: HANDSHAPES.FLAT_OPEN, lHand: HANDSHAPES.FLAT_OPEN },
                { t: 0.35, rArm: [-0.75, 0.35, -0.08], lArm: [-0.75, -0.35, 0.08], rElbow: [-1.45, -0.45, 0.25], lElbow: [-1.45, 0.45, -0.25], rHand: HANDSHAPES.FLAT_OPEN, lHand: HANDSHAPES.FLAT_OPEN, head: [0.14, 0, 0] },
                { t: 0.75, rArm: [-0.75, 0.35, -0.08], lArm: [-0.75, -0.35, 0.08], rElbow: [-1.45, -0.45, 0.25], lElbow: [-1.45, 0.45, -0.25], rHand: HANDSHAPES.FLAT_OPEN, lHand: HANDSHAPES.FLAT_OPEN, head: [0.16, 0, 0] },
                { t: 1.0, rArm: [-0.2, 0, -0.16], lArm: [-0.2, 0, 0.16], rElbow: [-0.55, 0, 0], lElbow: [-0.55, 0, 0], rHand: HANDSHAPES.FLAT_OPEN, lHand: HANDSHAPES.FLAT_OPEN, head: [0, 0, 0] },
            ],
        },
        thank_you: {
            title: "Thank You",
            islGloss: "THANK-YOU",
            duration: 2.5,
            keyframes: [
                { t: 0.0, rArm: [-0.2, 0, -0.16], rElbow: [-0.55, 0, 0], rHand: HANDSHAPES.FLAT_OPEN },
                { t: 0.35, rArm: [-1.1, 0.2, 0.15], rElbow: [-1.65, 0.15, 0.1], rHand: HANDSHAPES.FLAT_OPEN, head: [0.05, 0, 0] },
                { t: 0.75, rArm: [-0.65, 0.1, 0.12], rElbow: [-0.75, 0, 0], rHand: HANDSHAPES.FLAT_OPEN, head: [0.08, 0, 0] },
                { t: 1.0, rArm: [-0.2, 0, -0.16], rElbow: [-0.55, 0, 0], rHand: HANDSHAPES.FLAT_OPEN, head: [0, 0, 0] },
            ],
        },
        please: {
            title: "Please",
            islGloss: "PLEASE",
            duration: 2.6,
            keyframes: [
                { t: 0.0, rArm: [-0.2, 0, -0.16], rElbow: [-0.55, 0, 0], rHand: HANDSHAPES.FLAT_OPEN },
                { t: 0.3, rArm: [-0.75, 0.45, -0.15], rElbow: [-1.45, -0.4, 0.1], rHand: HANDSHAPES.FLAT_OPEN },
                { t: 0.55, rArm: [-0.85, 0.55, -0.05], rElbow: [-1.55, -0.5, 0.2], rHand: HANDSHAPES.FLAT_OPEN },
                { t: 0.8, rArm: [-0.75, 0.45, -0.15], rElbow: [-1.45, -0.4, 0.1], rHand: HANDSHAPES.FLAT_OPEN },
                { t: 1.0, rArm: [-0.2, 0, -0.16], rElbow: [-0.55, 0, 0], rHand: HANDSHAPES.FLAT_OPEN },
            ],
        },
        sorry: {
            title: "Sorry",
            islGloss: "SORRY",
            duration: 2.6,
            keyframes: [
                { t: 0.0, rArm: [-0.2, 0, -0.16], rElbow: [-0.55, 0, 0], rHand: HANDSHAPES.FIST },
                { t: 0.3, rArm: [-0.75, 0.45, -0.12], rElbow: [-1.45, -0.4, 0.1], rHand: HANDSHAPES.FIST, head: [0.08, 0.05, 0], brows: -0.2 },
                { t: 0.55, rArm: [-0.88, 0.52, -0.05], rElbow: [-1.55, -0.5, 0.15], rHand: HANDSHAPES.FIST, head: [0.10, -0.05, 0], brows: -0.2 },
                { t: 0.8, rArm: [-0.75, 0.45, -0.12], rElbow: [-1.45, -0.4, 0.1], rHand: HANDSHAPES.FIST, brows: -0.2 },
                { t: 1.0, rArm: [-0.2, 0, -0.16], rElbow: [-0.55, 0, 0], rHand: HANDSHAPES.FLAT_OPEN, head: [0, 0, 0] },
            ],
        },
        help: {
            title: "Help",
            islGloss: "HELP",
            duration: 2.8,
            keyframes: [
                { t: 0.0, rArm: [-0.2, 0, -0.16], lArm: [-0.2, 0, 0.16], rHand: HANDSHAPES.FIST, lHand: HANDSHAPES.FLAT_OPEN },
                { t: 0.35, rArm: [-0.65, 0.35, -0.05], lArm: [-0.65, -0.35, 0.05], rElbow: [-1.15, -0.3, 0], lElbow: [-1.15, 0.3, 0], rHand: HANDSHAPES.THUMB_UP, lHand: HANDSHAPES.FLAT_OPEN },
                { t: 0.72, rArm: [-0.95, 0.35, -0.05], lArm: [-0.95, -0.35, 0.05], rElbow: [-1.35, -0.3, 0], lElbow: [-1.35, 0.3, 0], rHand: HANDSHAPES.THUMB_UP, lHand: HANDSHAPES.FLAT_OPEN },
                { t: 1.0, rArm: [-0.2, 0, -0.16], lArm: [-0.2, 0, 0.16], rElbow: [-0.55, 0, 0], lElbow: [-0.55, 0, 0], rHand: HANDSHAPES.FLAT_OPEN, lHand: HANDSHAPES.FLAT_OPEN },
            ],
        },
        water: {
            title: "Water",
            islGloss: "WATER",
            duration: 2.6,
            keyframes: [
                { t: 0.0, rArm: [-0.2, 0, -0.16], rElbow: [-0.55, 0, 0], rHand: HANDSHAPES.THREE_W },
                { t: 0.35, rArm: [-1.05, 0.25, 0.1], rElbow: [-1.72, 0.1, 0.05], rHand: HANDSHAPES.THREE_W },
                { t: 0.55, rArm: [-0.98, 0.25, 0.1], rElbow: [-1.62, 0.1, 0.05], rHand: HANDSHAPES.THREE_W },
                { t: 0.75, rArm: [-1.05, 0.25, 0.1], rElbow: [-1.72, 0.1, 0.05], rHand: HANDSHAPES.THREE_W },
                { t: 1.0, rArm: [-0.2, 0, -0.16], rElbow: [-0.55, 0, 0], rHand: HANDSHAPES.FLAT_OPEN },
            ],
        },
        home: {
            title: "Home",
            islGloss: "HOME",
            duration: 2.8,
            keyframes: [
                { t: 0.0, rArm: [-0.2, 0, -0.16], lArm: [-0.2, 0, 0.16], rHand: HANDSHAPES.FLAT_OPEN, lHand: HANDSHAPES.FLAT_OPEN },
                { t: 0.35, rArm: [-0.85, 0.28, 0.25], lArm: [-0.85, -0.28, -0.25], rElbow: [-1.35, -0.3, 0.35], lElbow: [-1.35, 0.3, -0.35], rHand: HANDSHAPES.FLAT_OPEN, lHand: HANDSHAPES.FLAT_OPEN },
                { t: 0.75, rArm: [-0.85, 0.28, 0.25], lArm: [-0.85, -0.28, -0.25], rElbow: [-1.35, -0.3, 0.35], lElbow: [-1.35, 0.3, -0.35], rHand: HANDSHAPES.FLAT_OPEN, lHand: HANDSHAPES.FLAT_OPEN },
                { t: 1.0, rArm: [-0.2, 0, -0.16], lArm: [-0.2, 0, 0.16], rElbow: [-0.55, 0, 0], lElbow: [-0.55, 0, 0] },
            ],
        },
        book: {
            title: "Book",
            islGloss: "BOOK",
            duration: 2.8,
            keyframes: [
                { t: 0.0, rArm: [-0.2, 0, -0.16], lArm: [-0.2, 0, 0.16], rHand: HANDSHAPES.FLAT_OPEN, lHand: HANDSHAPES.FLAT_OPEN },
                { t: 0.3, rArm: [-0.65, 0.3, -0.05], lArm: [-0.65, -0.3, 0.05], rElbow: [-1.1, -0.35, 0], lElbow: [-1.1, 0.35, 0], rHand: HANDSHAPES.FLAT_OPEN, lHand: HANDSHAPES.FLAT_OPEN },
                { t: 0.7, rArm: [-0.65, 0.1, 0.35], lArm: [-0.65, -0.1, -0.35], rElbow: [-1.1, 0.05, -0.2], lElbow: [-1.1, -0.05, 0.2], rHand: HANDSHAPES.FLAT_OPEN, lHand: HANDSHAPES.FLAT_OPEN },
                { t: 1.0, rArm: [-0.2, 0, -0.16], lArm: [-0.2, 0, 0.16], rElbow: [-0.55, 0, 0], lElbow: [-0.55, 0, 0] },
            ],
        },
        what_is_your_name: {
            title: "What is your name?",
            islGloss: "YOUR NAME WHAT?",
            duration: 3.6,
            keyframes: [
                { t: 0.0, rArm: [-0.2, 0, -0.16], lArm: [-0.2, 0, 0.16], rHand: HANDSHAPES.FLAT_OPEN, lHand: HANDSHAPES.FLAT_OPEN },
                { t: 0.25, rArm: [-0.75, 0.1, 0.1], rElbow: [-0.55, 0, 0], rHand: HANDSHAPES.FLAT_OPEN, brows: 0.2 },
                { t: 0.55, rArm: [-0.7, 0.3, 0], lArm: [-0.7, -0.3, 0], rElbow: [-1.2, -0.3, 0], lElbow: [-1.2, 0.3, 0], rHand: HANDSHAPES.TWO_V, lHand: HANDSHAPES.TWO_V },
                { t: 0.8, rArm: [-0.6, 0.2, 0.4], lArm: [-0.6, -0.2, -0.4], rElbow: [-0.95, 0.15, 0], lElbow: [-0.95, -0.15, 0], rHand: HANDSHAPES.SPREAD, lHand: HANDSHAPES.SPREAD, brows: 0.5, head: [0.06, 0, 0.05] },
                { t: 1.0, rArm: [-0.2, 0, -0.16], lArm: [-0.2, 0, 0.16], rElbow: [-0.55, 0, 0], lElbow: [-0.55, 0, 0], brows: 0, head: [0, 0, 0] },
            ],
        },
        how_are_you: {
            title: "How are you?",
            islGloss: "YOU HOW?",
            duration: 3.2,
            keyframes: [
                { t: 0.0, rArm: [-0.2, 0, -0.16], lArm: [-0.2, 0, 0.16], rHand: HANDSHAPES.POINT },
                { t: 0.3, rArm: [-0.75, 0.05, 0.08], rElbow: [-0.65, 0, 0], rHand: HANDSHAPES.POINT, brows: 0.35 },
                { t: 0.65, rArm: [-0.72, 0.25, 0.25], lArm: [-0.72, -0.25, -0.25], rElbow: [-1.15, 0.25, 0], lElbow: [-1.15, -0.25, 0], rHand: HANDSHAPES.SPREAD, lHand: HANDSHAPES.SPREAD, brows: 0.5, head: [0.04, 0, 0.04] },
                { t: 1.0, rArm: [-0.2, 0, -0.16], lArm: [-0.2, 0, 0.16], rElbow: [-0.55, 0, 0], lElbow: [-0.55, 0, 0], brows: 0, head: [0, 0, 0] },
            ],
        },
        i_am_fine: {
            title: "I am fine.",
            islGloss: "I FINE",
            duration: 2.8,
            keyframes: [
                { t: 0.0, rArm: [-0.2, 0, -0.16], rHand: HANDSHAPES.POINT },
                { t: 0.3, rArm: [-0.75, 0.45, -0.1], rElbow: [-1.5, -0.45, 0.1], rHand: HANDSHAPES.POINT },
                { t: 0.65, rArm: [-0.78, 0.42, -0.05], rElbow: [-1.4, -0.4, 0.1], rHand: HANDSHAPES.SPREAD, head: [-0.04, 0, 0] },
                { t: 1.0, rArm: [-0.2, 0, -0.16], rElbow: [-0.55, 0, 0], rHand: HANDSHAPES.FLAT_OPEN, head: [0, 0, 0] },
            ],
        },
        i_need_help: {
            title: "I need help.",
            islGloss: "I HELP NEED",
            duration: 3.2,
            keyframes: [
                { t: 0.0, rArm: [-0.2, 0, -0.16], lArm: [-0.2, 0, 0.16], rHand: HANDSHAPES.POINT },
                { t: 0.28, rArm: [-0.75, 0.45, -0.1], rElbow: [-1.5, -0.45, 0.1], rHand: HANDSHAPES.POINT },
                { t: 0.65, rArm: [-0.85, 0.35, -0.05], lArm: [-0.85, -0.35, 0.05], rElbow: [-1.35, -0.3, 0], lElbow: [-1.35, 0.3, 0], rHand: HANDSHAPES.THUMB_UP, lHand: HANDSHAPES.FLAT_OPEN, head: [0.06, 0, 0] },
                { t: 1.0, rArm: [-0.2, 0, -0.16], lArm: [-0.2, 0, 0.16], rElbow: [-0.55, 0, 0], lElbow: [-0.55, 0, 0], head: [0, 0, 0] },
            ],
        },
        i_want_some_water: {
            title: "I want some water.",
            islGloss: "I WATER WANT",
            duration: 3.4,
            keyframes: [
                { t: 0.0, rArm: [-0.2, 0, -0.16], lArm: [-0.2, 0, 0.16], rHand: HANDSHAPES.POINT },
                { t: 0.25, rArm: [-0.75, 0.45, -0.1], rElbow: [-1.5, -0.45, 0.1], rHand: HANDSHAPES.POINT },
                { t: 0.55, rArm: [-1.05, 0.25, 0.1], rElbow: [-1.72, 0.1, 0.05], rHand: HANDSHAPES.THREE_W },
                { t: 0.8, rArm: [-0.72, 0.3, -0.05], lArm: [-0.72, -0.3, 0.05], rElbow: [-1.25, -0.2, 0], lElbow: [-1.25, 0.2, 0], rHand: HANDSHAPES.BUNCHED, lHand: HANDSHAPES.BUNCHED },
                { t: 1.0, rArm: [-0.2, 0, -0.16], lArm: [-0.2, 0, 0.16], rElbow: [-0.55, 0, 0], lElbow: [-0.55, 0, 0] },
            ],
        },
    };

    function getSequence(key) {
        const norm = String(key || "hello").toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "");
        if (SEQUENCES[norm]) return SEQUENCES[norm];
        // Alphabet single-letter pose fallback if 1 char A-Z
        if (/^[a-z]$/.test(norm)) {
            const shapeMap = { a: HANDSHAPES.THUMB_UP, b: HANDSHAPES.FLAT_OPEN, c: HANDSHAPES.BUNCHED, d: HANDSHAPES.POINT, l: HANDSHAPES.L_SHAPE, v: HANDSHAPES.TWO_V, w: HANDSHAPES.THREE_W, y: HANDSHAPES.Y_SHAPE };
            const hs = shapeMap[norm] || HANDSHAPES.SPREAD;
            return {
                title: `Letter ${norm.toUpperCase()}`,
                islGloss: norm.toUpperCase(),
                duration: 2.2,
                keyframes: [
                    { t: 0.0, rArm: [-0.2, 0, -0.16], rElbow: [-0.55, 0, 0], rHand: HANDSHAPES.FLAT_OPEN },
                    { t: 0.35, rArm: [-0.78, 0.15, 0.25], rElbow: [-1.35, 0.05, 0], rHand: hs },
                    { t: 0.75, rArm: [-0.78, 0.15, 0.25], rElbow: [-1.35, 0.05, 0], rHand: hs },
                    { t: 1.0, rArm: [-0.2, 0, -0.16], rElbow: [-0.55, 0, 0], rHand: HANDSHAPES.FLAT_OPEN },
                ],
            };
        }
        return SEQUENCES.hello;
    }

    return {
        HANDSHAPES,
        SEQUENCES,
        getSequence,
    };
})();
