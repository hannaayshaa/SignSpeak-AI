/**
 * SignSpeak AI — Multi-Pose Animated AI Assistant ("SignSpeak AI Partner")
 *
 * Cross-fades seamlessly between 3 consistent portraits of the exact SignSpeak AI lady:
 *   - welcome: /static/images/characters/ai_person_assistant.jpg (Idle / Warm Welcome)
 *   - wave:    /static/images/characters/ai_person_wave.jpg (Greeting / Celebrating / Smiling)
 *   - coach:   /static/images/characters/ai_person_coach.jpg (Listening / Talking / Explaining / Thinking)
 * Also renders an optional live 5-finger articulated HandSignAnimator PiP right on the stage
 * so she visibly demonstrates hand gestures and mistake corrections in real time.
 */

class AssistantAvatar {
    static POSES = {
        welcome: "/static/images/characters/ai_person_assistant.jpg",
        wave: "/static/images/characters/ai_person_wave.jpg",
        coach: "/static/images/characters/ai_person_coach.jpg",
    };

    constructor(containerId, options = {}) {
        this.container = document.getElementById(containerId);
        if (!this.container) return;

        this.speechBubbleEl = options.speechBubbleId ? document.getElementById(options.speechBubbleId) : null;
        this.waveformEl = options.waveformId ? document.getElementById(options.waveformId) : null;
        this.stateBadgeEl = options.stateBadgeId ? document.getElementById(options.stateBadgeId) : null;

        this.showHandPip = Boolean(options.showHandPip);
        this.muted = Boolean(options.muted);
        this.autoGreet = options.autoGreet !== false;
        this.minimized = false;
        this.visible = true;
        this.currentState = "Idle";
        this._talkAlternator = null;
        this.handAnimator = null;

        this._render();
        if (this.autoGreet) {
            this.playWelcomeSequence();
        } else {
            this.setState("Idle");
        }
    }

    _render() {
        const handPipHtml = this.showHandPip
            ? `
                <div class="ai-hand-pip" id="${this.container.id}-hand-pip">
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.2rem;">
                        <span style="font-size:0.64rem;font-weight:700;color:#c4b5fd;letter-spacing:0.04em;">SIGN GUIDE</span>
                        <span class="badge badge-blue" id="${this.container.id}-hand-lbl" style="padding:0.1rem 0.35rem;font-size:0.66rem;">HELLO</span>
                    </div>
                    <canvas id="${this.container.id}-hand-canvas" width="140" height="128"></canvas>
                </div>
            `
            : "";

        this.container.innerHTML = `
            <div class="ai-person-stage" data-state="Idle">
                <img src="${AssistantAvatar.POSES.welcome}" data-pose="welcome" alt="SignSpeak AI Welcoming" class="ai-person-layer ai-person-img active" draggable="false">
                <img src="${AssistantAvatar.POSES.wave}" data-pose="wave" alt="SignSpeak AI Greeting" class="ai-person-layer ai-person-img" draggable="false">
                <img src="${AssistantAvatar.POSES.coach}" data-pose="coach" alt="SignSpeak AI Coaching" class="ai-person-layer ai-person-img" draggable="false">
                ${handPipHtml}
            </div>
        `;
        this.stageEl = this.container.querySelector(".ai-person-stage");
        this.poseEls = {
            welcome: this.container.querySelector('img[data-pose="welcome"]'),
            wave: this.container.querySelector('img[data-pose="wave"]'),
            coach: this.container.querySelector('img[data-pose="coach"]'),
        };

        if (this.showHandPip && typeof window.HandSignAnimator !== "undefined") {
            this.handAnimator = new window.HandSignAnimator(`${this.container.id}-hand-canvas`, {
                labelId: `${this.container.id}-hand-lbl`,
            });
            this.handAnimator.showSign("HELLO", false);
        }
    }

    _setPose(poseName) {
        if (!this.poseEls) return;
        Object.entries(this.poseEls).forEach(([k, el]) => {
            if (el) el.classList.toggle("active", k === poseName);
        });
    }

    showSignGesture(signKey, isCorrection = false) {
        if (this.handAnimator) {
            this.handAnimator.showSign(signKey, isCorrection);
        }
    }

    setState(stateName) {
        this.currentState = stateName || "Idle";
        if (this._talkAlternator) {
            clearInterval(this._talkAlternator);
            this._talkAlternator = null;
        }
        if (this.stageEl) this.stageEl.setAttribute("data-state", this.currentState);
        if (this.stateBadgeEl) this.stateBadgeEl.textContent = this.currentState;
        if (this.waveformEl) {
            this.waveformEl.classList.toggle("active", this.currentState === "Talking" || this.currentState === "Greeting");
        }

        if (["Greeting", "Celebrating", "Smiling"].includes(this.currentState)) {
            this._setPose("wave");
        } else if (["Listening", "Thinking", "Explaining"].includes(this.currentState)) {
            this._setPose("coach");
        } else if (this.currentState === "Talking") {
            let toggle = true;
            this._setPose("coach");
            this._talkAlternator = setInterval(() => {
                toggle = !toggle;
                this._setPose(toggle ? "coach" : "welcome");
            }, 650);
        } else {
            this._setPose("welcome");
        }
    }

    setSpeechText(text) {
        if (this.speechBubbleEl) this.speechBubbleEl.textContent = text;
    }

    speak(text, onDone = null) {
        this.setSpeechText(text);
        if (this.muted || !("speechSynthesis" in window)) {
            this.setState("Talking");
            setTimeout(() => {
                this.setState("Idle");
                if (onDone) onDone();
            }, Math.min(3400, Math.max(1200, text.length * 36)));
            return;
        }
        window.speechSynthesis.cancel();
        const utt = new SpeechSynthesisUtterance(text);
        utt.rate = 1.04;
        utt.pitch = 1.1;
        const voices = window.speechSynthesis.getVoices();
        const pref = voices.find((v) => /en-IN|en-US|en-GB/i.test(v.lang) && /female|zira|aria|samantha|google/i.test(v.name));
        if (pref) utt.voice = pref;

        utt.onstart = () => this.setState("Talking");
        utt.onend = () => {
            this.setState("Idle");
            if (onDone) onDone();
        };
        utt.onerror = () => this.setState("Idle");
        window.speechSynthesis.speak(utt);
    }

    playWelcomeSequence() {
        const greeting = "Hello! Welcome to SignSpeak AI. Show me any hand sign and I will respond right away!";
        this.setSpeechText(greeting);
        this.setState("Greeting");
        this.showSignGesture("HELLO", false);
        setTimeout(() => {
            if (!this.muted) {
                this.speak(greeting);
            } else {
                this.setState("Smiling");
                setTimeout(() => this.setState("Idle"), 1800);
            }
        }, 700);
    }

    setMuted(muted) {
        this.muted = Boolean(muted);
        if (this.muted && "speechSynthesis" in window) {
            window.speechSynthesis.cancel();
            this.setState("Idle");
        }
    }

    setMinimized(minimized) {
        this.minimized = Boolean(minimized);
        const stageEl = this.container.closest(".avatar-stage") || this.container;
        stageEl.style.height = this.minimized ? "185px" : "300px";
    }

    setVisible(visible) {
        this.visible = Boolean(visible);
        const card = this.container.closest(".avatar-assistant-card");
        if (card) card.style.display = this.visible ? "" : "none";
    }

    setAutoGreet(enabled) {
        this.autoGreet = Boolean(enabled);
    }

    resize() {}
}

window.AssistantAvatar = AssistantAvatar;
