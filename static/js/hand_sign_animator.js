/**
 * SignSpeak AI — Articulated 5-Finger Hand Sign Visualizer (<canvas>)
 *
 * Smoothly animates exact ASL alphabet (A-Z) and key ISL gesture handshapes & motion
 * cues with 5 articulated multi-joint fingers so the AI Lady can visually demonstrate
 * every letter/sign AND immediately show the right posture when correcting mistakes.
 */

class HandSignAnimator {
    // Pose descriptor: [thumb, index, middle, ring, pinky, spread(0..1), wristTiltDeg, motionType]
    // Finger curl: 0.0 = straight up, 0.5 = half-bent/hooked, 1.0 = closed fist
    // Thumb also supports thumbCross (0..1) via optional object overrides.
    static POSES = {
        A: { f: [0.18, 0.95, 0.95, 0.95, 0.95], spread: 0.15, tilt: 0, tip: "Make a compact closed fist with thumb resting upright alongside index knuckle." },
        B: { f: [0.75, 0.0, 0.0, 0.0, 0.0], spread: 0.05, tilt: 0, tip: "Hold all 4 fingers straight up together; tuck thumb neatly across palm." },
        C: { f: [0.42, 0.48, 0.48, 0.48, 0.48], spread: 0.1, tilt: -22, tip: "Curve thumb and all 4 fingers smoothly into a rounded 'C' arc." },
        D: { f: [0.58, 0.0, 0.85, 0.88, 0.90], spread: 0.12, tilt: 0, tip: "Point index finger straight up; touch thumb tip with curled middle/ring/pinky." },
        E: { f: [0.85, 0.72, 0.72, 0.72, 0.72], spread: 0.06, tilt: 0, tip: "Curl fingertips softly onto thumb tucked across lower palm." },
        F: { f: [0.55, 0.68, 0.04, 0.02, 0.02], spread: 0.45, tilt: 0, tip: "Touch thumb and index tips in a neat circle; extend middle, ring, pinky up." },
        G: { f: [0.12, 0.05, 0.95, 0.95, 0.95], spread: 0.2, tilt: -68, tip: "Turn hand sideways and extend index finger & thumb horizontally." },
        H: { f: [0.55, 0.04, 0.04, 0.95, 0.95], spread: 0.08, tilt: -72, tip: "Extend index & middle fingers together pointing sideways; fold ring & pinky." },
        I: { f: [0.75, 0.95, 0.95, 0.95, 0.0], spread: 0.15, tilt: 0, tip: "Raise ONLY your pinky finger straight up; curl all other fingers tightly." },
        J: { f: [0.75, 0.95, 0.95, 0.95, 0.0], spread: 0.15, tilt: -14, motion: "arc", tip: "Raise pinky finger and trace a small 'J' scoop downward & upward." },
        K: { f: [0.22, 0.0, 0.12, 0.95, 0.95], spread: 0.38, tilt: 0, tip: "Extend index & middle in a V with thumb tucked cleanly between their base." },
        L: { f: [0.0, 0.0, 0.95, 0.95, 0.95], spread: 0.9, tilt: 0, tip: "Extend index finger straight up & thumb straight out (90° L-shape); fold 3 fingers." },
        M: { f: [0.85, 0.80, 0.80, 0.80, 0.96], spread: 0.05, tilt: 5, tip: "Drape index, middle, and ring fingers cleanly over your tucked thumb." },
        N: { f: [0.82, 0.78, 0.78, 0.95, 0.95], spread: 0.05, tilt: 5, tip: "Drape index and middle fingers over your tucked thumb; curl ring & pinky." },
        O: { f: [0.55, 0.62, 0.62, 0.64, 0.66], spread: 0.05, tilt: -15, tip: "Curve all fingertips smoothly together to meet thumb tip in an 'O'." },
        P: { f: [0.22, 0.05, 0.25, 0.95, 0.95], spread: 0.35, tilt: 135, tip: "Form a 'K' shape angled downward with middle finger tilted forward." },
        Q: { f: [0.15, 0.12, 0.95, 0.95, 0.95], spread: 0.25, tilt: 150, tip: "Extend thumb & index downward like pinching downward." },
        R: { f: [0.75, 0.04, 0.10, 0.95, 0.95], spread: -0.25, tilt: 0, tip: "Cross middle finger slightly behind/over index finger; curl ring & pinky." },
        S: { f: [0.68, 0.96, 0.96, 0.96, 0.96], spread: 0.05, tilt: 0, tip: "Make a tight fist with your thumb wrapped across the front of curled fingers." },
        T: { f: [0.52, 0.84, 0.95, 0.95, 0.95], spread: 0.1, tilt: 0, tip: "Tuck thumb tip snugly under your curled index finger inside a fist." },
        U: { f: [0.75, 0.0, 0.0, 0.95, 0.95], spread: 0.02, tilt: 0, tip: "Extend index and middle fingers straight up pressed together; curl others." },
        V: { f: [0.72, 0.0, 0.0, 0.95, 0.95], spread: 0.65, tilt: 0, tip: "Extend index and middle fingers spread open in a crisp 'V'; curl others." },
        W: { f: [0.75, 0.0, 0.0, 0.0, 0.95], spread: 0.52, tilt: 0, tip: "Extend index, middle, and ring fingers spread apart; thumb holds pinky down." },
        X: { f: [0.70, 0.45, 0.95, 0.95, 0.95], spread: 0.1, tilt: 0, tip: "Bend only your index finger into a hook; keep other fingers curled." },
        Y: { f: [0.0, 0.95, 0.95, 0.95, 0.0], spread: 0.88, tilt: 0, tip: "Extend ONLY thumb and pinky finger out cleanly; curl middle 3 fingers." },
        Z: { f: [0.72, 0.0, 0.95, 0.95, 0.95], spread: 0.15, tilt: 0, motion: "zigzag", tip: "Point index finger up and trace a crisp 'Z' path in the air." },
        HELLO: { f: [0.05, 0.02, 0.02, 0.02, 0.02], spread: 0.55, tilt: 6, motion: "wave", tip: "Open palm with all 5 fingers gently extended near shoulder; wave smoothly." },
        THANK_YOU: { f: [0.15, 0.02, 0.02, 0.02, 0.02], spread: 0.1, tilt: -14, motion: "forward", tip: "Flat fingers together touching chin area and gliding politely outward." },
        PLEASE: { f: [0.12, 0.02, 0.02, 0.02, 0.02], spread: 0.08, tilt: -8, motion: "circle", tip: "Flat open palm resting over chest moving in a gentle circle." },
        HELP: { f: [0.0, 0.92, 0.92, 0.92, 0.92], spread: 0.3, tilt: 0, motion: "lift", tip: "Firm fist with thumb upright (A-hand) lifted smoothly upward." },
        WATER: { f: [0.72, 0.0, 0.0, 0.0, 0.95], spread: 0.52, tilt: 0, motion: "tap", tip: "Hold 3 fingers ('W' shape) and tap gently near chin twice." },
        SORRY: { f: [0.55, 0.95, 0.95, 0.95, 0.95], spread: 0.05, tilt: 0, motion: "circle", tip: "Closed fist ('S'/'A') rubbed in a small circle over heart." },
        LOVE: { f: [0.0, 0.0, 0.95, 0.95, 0.0], spread: 0.85, tilt: 0, tip: "Extend Thumb, Index, and Pinky together (ILY sign); curl middle & ring." },
        YES: { f: [0.62, 0.95, 0.95, 0.95, 0.95], spread: 0.05, tilt: 0, motion: "nod", tip: "Closed 'S' fist nodding up and down like a head nod." },
        GOOD: { f: [0.12, 0.02, 0.02, 0.02, 0.02], spread: 0.12, tilt: -10, motion: "forward", tip: "Flat open palm moving cleanly outward from lips." },
        GOODBYE: { f: [0.08, 0.02, 0.02, 0.02, 0.02], spread: 0.4, tilt: 0, motion: "wave", tip: "Open fingers waving goodbye cleanly side to side." },
    };

    constructor(canvasEl, options = {}) {
        this.canvas = typeof canvasEl === "string" ? document.getElementById(canvasEl) : canvasEl;
        if (!this.canvas) return;
        this.ctx = this.canvas.getContext("2d");
        this.hintEl = options.hintId ? document.getElementById(options.hintId) : null;
        this.labelEl = options.labelId ? document.getElementById(options.labelId) : null;

        this.targetKey = "HELLO";
        this.isCorrection = false;
        this.current = { f: [0.05, 0.02, 0.02, 0.02, 0.02], spread: 0.55, tilt: 0 };
        this.goal = { ...HandSignAnimator.POSES.HELLO };

        this._loop();
    }

    static getCoachingTip(signKey) {
        const clean = String(signKey || "HELLO").toUpperCase().trim().replace(/\s+/g, "_");
        return (HandSignAnimator.POSES[clean] && HandSignAnimator.POSES[clean].tip)
            || `Keep hand upright in center view while forming '${clean}'.`;
    }

    showSign(signKey, isCorrection = false) {
        const clean = String(signKey || "HELLO").toUpperCase().trim().replace(/\s+/g, "_");
        this.targetKey = clean;
        this.isCorrection = Boolean(isCorrection);
        const pose = HandSignAnimator.POSES[clean] || HandSignAnimator.POSES.HELLO;
        this.goal = { ...pose };
        if (this.labelEl) {
            this.labelEl.textContent = clean.replace(/_/g, " ");
        }
        if (this.hintEl) {
            this.hintEl.textContent = pose.tip;
        }
    }

    _lerp(a, b, t) {
        return a + (b - a) * t;
    }

    _drawFinger(cx, baseY, angleRad, len, width, curl, accentGlow) {
        const ctx = this.ctx;
        ctx.save();
        ctx.translate(cx, baseY);
        ctx.rotate(angleRad);
        ctx.lineCap = "round";
        ctx.lineJoin = "round";

        // Smoothly fold finger from straight up (-len) down onto the palm front (+len*0.36)
        const tipY = -len * (1.0 - curl * 1.36);

        // Outer soft neon border for extended active fingers
        if (curl < 0.3) {
            ctx.beginPath();
            ctx.moveTo(0, 0);
            ctx.lineTo(0, tipY);
            ctx.strokeStyle = accentGlow;
            ctx.lineWidth = width + 5;
            ctx.stroke();
        }

        // Skin-shaded finger body
        const grad = ctx.createLinearGradient(-width / 2, 0, width / 2, tipY);
        grad.addColorStop(0, curl > 0.55 ? "#d89572" : "#e5ab8a");
        grad.addColorStop(1, curl > 0.55 ? "#bd7956" : "#f7cbb0");
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.lineTo(0, tipY);
        ctx.strokeStyle = grad;
        ctx.lineWidth = width;
        ctx.stroke();

        // Dark knuckle fold rim when curled down into palm
        if (curl > 0.55) {
            ctx.beginPath();
            ctx.arc(0, 0, width * 0.48, Math.PI, 0);
            ctx.strokeStyle = "rgba(96, 44, 22, 0.38)";
            ctx.lineWidth = 2;
            ctx.stroke();
        } else {
            ctx.fillStyle = "rgba(120, 58, 32, 0.28)";
            ctx.fillRect(-width * 0.35, tipY * 0.42, width * 0.7, 1.5);
            ctx.fillRect(-width * 0.32, tipY * 0.72, width * 0.64, 1.5);
        }

        // Fingertip / fingernail highlight
        ctx.beginPath();
        ctx.arc(0, tipY, width * 0.34, 0, Math.PI * 2);
        ctx.fillStyle = curl > 0.55 ? "#c5805d" : "#fde3d2";
        ctx.fill();

        ctx.restore();
    }

    _loop() {
        requestAnimationFrame(() => this._loop());
        if (!this.ctx || !this.canvas) return;

        // Interpolate smoothly toward goal finger curls
        for (let i = 0; i < 5; i++) {
            this.current.f[i] = this._lerp(this.current.f[i], this.goal.f[i], 0.14);
        }
        this.current.spread = this._lerp(this.current.spread, this.goal.spread, 0.14);
        this.current.tilt = this._lerp(this.current.tilt, this.goal.tilt || 0, 0.12);

        const w = this.canvas.width;
        const h = this.canvas.height;
        const ctx = this.ctx;
        ctx.clearRect(0, 0, w, h);

        const t = performance.now() * 0.004;
        let dx = 0;
        let dy = 0;
        let waveAngle = 0;
        const m = this.goal.motion;
        if (m === "wave") {
            waveAngle = Math.sin(t * 1.45) * 0.22;
            dx = Math.sin(t * 1.45) * 8;
        } else if (m === "circle") {
            dx = Math.cos(t * 1.4) * 7;
            dy = Math.sin(t * 1.4) * 7;
        } else if (m === "nod" || m === "tap") {
            dy = Math.sin(t * 1.9) * 7;
        } else if (m === "lift" || m === "forward") {
            dy = -Math.abs(Math.sin(t * 1.3)) * 10;
        } else if (m === "arc") {
            dx = Math.sin(t * 1.3) * 8;
            dy = Math.cos(t * 1.3) * 5;
        } else if (m === "zigzag") {
            dx = Math.sin(t * 2.0) * 10;
            dy = Math.cos(t * 1.0) * 6;
        } else {
            dy = Math.sin(t * 0.7) * 2;
        }

        const glowColor = this.isCorrection ? "rgba(52, 211, 153, 0.65)" : "rgba(56, 189, 248, 0.55)";

        ctx.save();
        ctx.translate(w * 0.5 + dx, h * 0.64 + dy);
        ctx.rotate((this.current.tilt * Math.PI) / 180 + waveAngle);

        // Wrist & Forearm cuff hint (purple SignSpeak sleeve accent)
        ctx.fillStyle = "#6d28d9";
        ctx.beginPath();
        ctx.roundRect(-24, 18, 48, 36, 10);
        ctx.fill();

        // Palm body
        const palmGrad = ctx.createLinearGradient(-34, -36, 34, 24);
        palmGrad.addColorStop(0, "#f3bfa0");
        palmGrad.addColorStop(1, "#da9571");
        ctx.fillStyle = palmGrad;
        ctx.strokeStyle = this.isCorrection ? "rgba(52, 211, 153, 0.8)" : "rgba(168, 85, 247, 0.6)";
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.roundRect(-34, -36, 68, 62, 18);
        ctx.fill();
        ctx.stroke();

        const sp = this.current.spread;
        const fingers = [
            { x: -23, y: -32, a: -0.22 * sp - 0.04, l: 60, w: 13, c: this.current.f[1] },
            { x: -7, y: -34, a: -0.05 * sp, l: 68, w: 13.5, c: this.current.f[2] },
            { x: 9, y: -33, a: 0.09 * sp + 0.02, l: 62, w: 13, c: this.current.f[3] },
            { x: 24, y: -29, a: 0.24 * sp + 0.08, l: 50, w: 11.5, c: this.current.f[4] },
        ];
        // Draw curled fingers first (tucked cleanly into palm), then extended fingers upright
        fingers.filter((fn) => fn.c >= 0.45).forEach((fn) => this._drawFinger(fn.x, fn.y, fn.a, fn.l, fn.w, fn.c, glowColor));
        fingers.filter((fn) => fn.c < 0.45).forEach((fn) => this._drawFinger(fn.x, fn.y, fn.a, fn.l, fn.w, fn.c, glowColor));

        // Thumb cleanly angles out (-1.32 rad = ~75 deg L-shape) or across palm (+0.55 rad) when folded
        const thumbAngle = -1.28 + this.current.f[0] * 1.85;
        this._drawFinger(-30, 4, thumbAngle, 46, 13.5, this.current.f[0] * 0.48, glowColor);

        ctx.restore();
    }
}

window.HandSignAnimator = HandSignAnimator;
