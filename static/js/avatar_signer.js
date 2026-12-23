/**
 * SignSpeak AI — Sign Language Character Component
 *
 * Displays the exact SignSpeak AI signer portrait alongside the live articulated
 * 5-finger HandSignAnimator canvas so every letter (A-Z) and ISL word renders accurate
 * handshape, finger positions, movement cues, and Play/Pause/Replay/Slow-Motion playback.
 */

class SignLanguageAvatar {
    static VERIFIED_SIGNS = {
        hello: { label: "Hello", gloss: "HELLO", cue: "Open dominant hand raised gently near forehead/shoulder; warm wave", state: "Greeting" },
        goodbye: { label: "Goodbye", gloss: "GOODBYE", cue: "Open palm facing outward, smooth closing wave", state: "Greeting" },
        thank_you: { label: "Thank You", gloss: "THANK-YOU", cue: "Touch fingertips near chin/lips, move smoothly forward", state: "Celebrating" },
        please: { label: "Please", gloss: "PLEASE", cue: "Flat dominant palm resting lightly on chest in gentle circular motion", state: "Smiling" },
        sorry: { label: "Sorry", gloss: "SORRY", cue: "Closed fist placed over heart/chest, small circular nod", state: "Talking" },
        help: { label: "Help", gloss: "HELP", cue: "Thumbs-up fist resting on open flat palm lifted gently upward", state: "Smiling" },
        water: { label: "Water", gloss: "WATER", cue: "Fingers in 'W' / cupped drinking gesture tapped near chin", state: "Talking" },
        home: { label: "Home", gloss: "HOME", cue: "Fingertips gathered touching cheek then moving gently outward", state: "Talking" },
        go: { label: "Go", gloss: "GO", cue: "Index fingers pointing forward moving decisively ahead", state: "Talking" },
        food: { label: "Food", gloss: "FOOD", cue: "Bunched fingertips brought twice softly toward mouth", state: "Talking" },
        mother: { label: "Mother", gloss: "MOTHER", cue: "Open thumb/palm resting near chin/nose ring cue in ISL", state: "Smiling" },
        father: { label: "Father", gloss: "FATHER", cue: "Dominant thumb tapping cheek/upper brow in ISL kinship sign", state: "Talking" },
        school: { label: "School", gloss: "SCHOOL", cue: "Clap palms smoothly together twice while looking attentive", state: "Smiling" },
        teacher: { label: "Teacher", gloss: "TEACHER", cue: "Fingertips opening outward from forehead (imparting knowledge)", state: "Talking" },
        hospital: { label: "Hospital", gloss: "HOSPITAL", cue: "Trace small plus/cross shape smoothly on upper arm/chest", state: "Talking" },
        what: { label: "What", gloss: "WHAT", cue: "Open palms upturned with slight curious head tilt & raised brows", state: "Thinking" },
        where: { label: "Where", gloss: "WHERE", cue: "Index finger raised, small side-to-side inquiry motion at clause end", state: "Thinking" },
        friend: { label: "Friend", gloss: "FRIEND", cue: "Both index fingers softly hooking together in camaraderie", state: "Celebrating" },
        eat: { label: "Eat", gloss: "EAT", cue: "Bunched fingertips moving smoothly toward mouth", state: "Talking" },
        drink: { label: "Drink", gloss: "DRINK", cue: "C-handshape tilted softly toward lips", state: "Talking" },
        you: { label: "You", gloss: "YOU", cue: "Index finger pointing smoothly toward conversation partner", state: "Talking" },
        me: { label: "Me", gloss: "ME", cue: "Index finger pointing smoothly toward center of chest", state: "Idle" },
    };

    constructor(containerId, options = {}) {
        this.container = document.getElementById(containerId);
        if (!this.container) return;

        this.imageUrl = options.imageUrl || "/static/images/characters/ai_person_signer.jpg";
        this.captionEl = options.captionId ? document.getElementById(options.captionId) : null;
        this.glossEl = options.glossId ? document.getElementById(options.glossId) : null;
        this.progressEl = options.progressId ? document.getElementById(options.progressId) : null;

        this.speed = 1.0;
        this.playlist = ["hello"];
        this.playlistIdx = 0;
        this.isPlaying = false;
        this._stepTimer = null;
        this._progressTimer = null;
        this.handAnimator = null;

        this._buildViewportDOM();
        this.loadSign(this.playlist[0], false);
    }

    _buildViewportDOM() {
        this.container.innerHTML = `
            <div class="ai-person-stage" data-state="Idle">
                <span class="badge badge-purple signer-hud-badge" style="position:absolute;top:10px;left:10px;z-index:8;background:rgba(10,16,38,0.86);backdrop-filter:blur(8px);">SignSpeak ISL</span>
                <img src="${this.imageUrl}" alt="SignSpeak Sign Language Guide" class="ai-person-layer ai-person-img active" draggable="false">
                <div class="ai-hand-pip" style="bottom:68px;right:10px;width:118px;">
                    <div style="font-size:0.62rem;font-weight:700;color:#67e8f9;margin-bottom:0.15rem;">HAND GESTURE</div>
                    <canvas id="${this.container.id}-signer-hand" width="136" height="122"></canvas>
                </div>
                <div style="position:absolute;left:10px;right:10px;bottom:10px;z-index:8;background:rgba(10,16,38,0.88);border:1px solid rgba(139,92,246,0.38);border-radius:10px;padding:0.45rem 0.65rem;backdrop-filter:blur(8px);">
                    <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;flex-wrap:wrap;">
                        <strong class="signer-hud-word" style="font-size:0.86rem;color:#c4b5fd;">HELLO</strong>
                        <span class="signer-hud-letters" style="font-size:0.72rem;color:#67e8f9;letter-spacing:0.08em;">H &bull; E &bull; L &bull; L &bull; O</span>
                    </div>
                    <div class="signer-hud-cue" style="font-size:0.74rem;color:#cbd5e1;margin-top:0.15rem;line-height:1.3;"></div>
                </div>
            </div>
        `;
        this.stageEl = this.container.querySelector(".ai-person-stage");
        this.hudBadge = this.container.querySelector(".signer-hud-badge");
        this.hudWord = this.container.querySelector(".signer-hud-word");
        this.hudLetters = this.container.querySelector(".signer-hud-letters");
        this.hudCue = this.container.querySelector(".signer-hud-cue");

        if (typeof window.HandSignAnimator !== "undefined") {
            this.handAnimator = new window.HandSignAnimator(`${this.container.id}-signer-hand`);
        }
    }

    _lookupSign(key) {
        const clean = String(key || "hello").toLowerCase().trim().replace(/\s+/g, "_");
        if (SignLanguageAvatar.VERIFIED_SIGNS[clean]) {
            return { key: clean, ...SignLanguageAvatar.VERIFIED_SIGNS[clean] };
        }
        const upper = clean.toUpperCase().replace(/_/g, " ");
        const tip = typeof window.HandSignAnimator !== "undefined"
            ? window.HandSignAnimator.getCoachingTip(upper)
            : `Form '${upper}' cleanly with steady handshapes.`;
        return {
            key: clean,
            label: upper || "SIGN",
            gloss: upper || "SIGN",
            cue: tip,
            state: "Talking",
        };
    }

    loadSign(keyOrSeq, autoplay = true) {
        if (Array.isArray(keyOrSeq) && keyOrSeq.length > 0) {
            return this.loadSequence(keyOrSeq, autoplay);
        }
        this.playlist = [String(keyOrSeq || "hello")];
        this.playlistIdx = 0;
        this._showItemAt(0, autoplay);
    }

    loadSequence(keys, autoplay = true) {
        if (!Array.isArray(keys) || keys.length === 0) return;
        this.playlist = keys.map((k) => String(k));
        this.playlistIdx = 0;
        this._showItemAt(0, autoplay);
    }

    _showItemAt(idx, autoplay = true) {
        this._clearTimers();
        const item = this._lookupSign(this.playlist[idx] || "hello");
        if (this.captionEl) this.captionEl.textContent = item.label;
        if (this.glossEl) {
            const fullGloss = this.playlist.map((k) => this._lookupSign(k).gloss).join(" → ");
            this.glossEl.textContent = `ISL Gloss: ${fullGloss}`;
        }
        this.hudBadge.textContent = `ISL Sign (${idx + 1}/${this.playlist.length})`;
        this.hudWord.textContent = item.gloss;
        const letters = item.label.replace(/[^A-Za-z]/g, "").toUpperCase().split("").join(" • ");
        this.hudLetters.textContent = letters || item.gloss;
        this.hudCue.textContent = item.cue;

        if (this.handAnimator) {
            this.handAnimator.showSign(item.key, false);
        }
        if (this.progressEl) this.progressEl.style.width = "0%";
        if (this.stageEl) this.stageEl.setAttribute("data-state", item.state || "Greeting");
        if (autoplay) {
            this.play();
        }
    }

    _clearTimers() {
        if (this._stepTimer) {
            clearTimeout(this._stepTimer);
            this._stepTimer = null;
        }
        if (this._progressTimer) {
            clearInterval(this._progressTimer);
            this._progressTimer = null;
        }
    }

    play() {
        this._clearTimers();
        this.isPlaying = true;
        const durationMs = Math.round(2200 / Math.max(0.25, this.speed));
        const started = performance.now();
        const item = this._lookupSign(this.playlist[this.playlistIdx] || "hello");
        if (this.stageEl) this.stageEl.setAttribute("data-state", item.state || "Talking");

        this._progressTimer = setInterval(() => {
            if (!this.isPlaying) return;
            const pct = Math.min(100, Math.round(((performance.now() - started) / durationMs) * 100));
            if (this.progressEl) this.progressEl.style.width = `${pct}%`;
        }, 60);

        this._stepTimer = setTimeout(() => {
            if (!this.isPlaying) return;
            if (this.playlistIdx + 1 < this.playlist.length) {
                this.playlistIdx += 1;
                this._showItemAt(this.playlistIdx, true);
            } else {
                this.isPlaying = false;
                if (this._progressTimer) clearInterval(this._progressTimer);
                if (this.progressEl) this.progressEl.style.width = "100%";
                if (this.stageEl) this.stageEl.setAttribute("data-state", "Idle");
            }
        }, durationMs);
    }

    pause() {
        this.isPlaying = false;
        this._clearTimers();
        if (this.stageEl) this.stageEl.setAttribute("data-state", "Idle");
    }

    replay() {
        this.playlistIdx = 0;
        this._showItemAt(0, true);
    }

    setSpeed(mult) {
        this.speed = Math.max(0.25, Math.min(2.0, Number(mult) || 1.0));
    }

    toggleFullscreen() {
        const card = this.container.closest(".signer-stage-card") || this.container;
        if (!document.fullscreenElement) {
            card.requestFullscreen?.().catch(() => {});
        } else {
            document.exitFullscreen?.().catch(() => {});
        }
    }

    resize() {}

    exportWebM() {
        return Promise.reject(new Error("WebM recording requires an active 3D WebGL stream."));
    }
}

window.SignLanguageAvatar = SignLanguageAvatar;
