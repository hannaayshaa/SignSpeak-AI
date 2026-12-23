/**
 * SignSpeak AI — Real-time Detection Loop, Prediction Stabilization & Text Conversion
 */

(() => {
    const REQUIRED_STABLE_FRAMES = 2;
    const CAPTURE_INTERVAL_MS = 240;

    const videoEl = document.getElementById("webcam-video");
    const canvasEl = document.getElementById("capture-canvas");
    const placeholderEl = document.getElementById("webcam-placeholder");
    const overlayPill = document.getElementById("webcam-overlay-pill");
    const cameraStatusBadge = document.getElementById("camera-status-badge");
    const modelReadyPill = document.getElementById("model-ready-pill");
    const errorBanner = document.getElementById("detection-error-banner");

    const startBtn = document.getElementById("start-camera-btn");
    const stopBtn = document.getElementById("stop-camera-btn");
    const manualCommitBtn = document.getElementById("manual-commit-btn");
    const thresholdSlider = document.getElementById("threshold-slider");
    const thresholdLabel = document.getElementById("threshold-label");

    const signBadge = document.getElementById("predicted-sign-badge");
    const confPercentText = document.getElementById("confidence-percent-text");
    const confBar = document.getElementById("confidence-bar");
    const statusText = document.getElementById("prediction-status-text");
    const stabilityBadge = document.getElementById("stability-badge");
    const topCandidatesEl = document.getElementById("top-candidates");
    const handPreviewContainer = document.getElementById("hand-preview-container");

    const sentenceBox = document.getElementById("recognized-sentence");
    const autoAppendToggle = document.getElementById("auto-append-toggle");
    const autoSpeakToggle = document.getElementById("auto-speak-toggle");
    const addSpaceBtn = document.getElementById("btn-add-space");
    const deleteCharBtn = document.getElementById("btn-delete-char");
    const clearTextBtn = document.getElementById("btn-clear-text");
    const copyTextBtn = document.getElementById("btn-copy-text");
    const speakTextBtn = document.getElementById("btn-speak-text");

    const webcam = new window.WebcamManager(videoEl, canvasEl);
    let loopTimer = null;
    let inFlight = false;
    let modelLoaded = false;

    // Stabilization state to prevent repeated consecutive letters
    let candidateSign = null;
    let candidateCount = 0;
    let lastCommittedSign = null;
    let handClearedSinceCommit = true;
    let lastLiveSign = null;
    let lastLiveFrameDataUrl = null;

    function showError(message) {
        errorBanner.textContent = message;
        errorBanner.classList.add("show");
    }

    function clearError() {
        errorBanner.textContent = "";
        errorBanner.classList.remove("show");
    }

    function getThreshold() {
        return Number(thresholdSlider.value) / 100;
    }

    function resetStability() {
        candidateSign = null;
        candidateCount = 0;
        stabilityBadge.textContent = `Stability: 0/${REQUIRED_STABLE_FRAMES}`;
    }

    function applySignToSentence(sign) {
        const upper = String(sign).toUpperCase();
        if (upper === "NOTHING") {
            return false;
        }
        if (upper === "SPACE") {
            sentenceBox.value += " ";
            return true;
        }
        if (upper === "DEL" || upper === "DELETE") {
            sentenceBox.value = sentenceBox.value.slice(0, -1);
            return true;
        }
        sentenceBox.value += upper;
        return true;
    }

    async function persistConfirmedPrediction(frameDataUrl) {
        if (!frameDataUrl) return;
        try {
            await window.SignSpeak.apiFetch("/api/predict", {
                method: "POST",
                body: JSON.stringify({
                    image: frameDataUrl,
                    recognized_text: sentenceBox.value,
                    confidence_threshold: getThreshold(),
                    save_history: true,
                }),
            });
        } catch (_) {
            // Do not interrupt live loop if history persistence encounters a transient issue
        }
    }

    async function checkModelStatus() {
        try {
            const res = await window.SignSpeak.apiFetch("/api/model-status");
            const model = res.model || {};
            modelLoaded = Boolean(model.loaded);
            if (modelLoaded) {
                modelReadyPill.className = "badge badge-success";
                modelReadyPill.textContent = `CNN Ready (${model.num_classes} classes)`;
                clearError();
            } else {
                modelReadyPill.className = "badge badge-danger";
                modelReadyPill.textContent = "Model Missing";
                showError(model.error || "Trained CNN model not found. Run model/train_model.py first.");
            }
        } catch (err) {
            modelReadyPill.className = "badge badge-danger";
            modelReadyPill.textContent = "Status Error";
            showError(err.message);
        }
    }

    async function processFrame() {
        if (!webcam.isRunning || inFlight) return;
        const frameDataUrl = webcam.captureFrameDataUrl(0.82);
        if (!frameDataUrl) return;

        inFlight = true;
        lastLiveFrameDataUrl = frameDataUrl;

        try {
            const data = await window.SignSpeak.apiFetch("/api/predict", {
                method: "POST",
                body: JSON.stringify({
                    image: frameDataUrl,
                    confidence_threshold: getThreshold(),
                    save_history: false,
                }),
            });

            clearError();

            if (!data.hand_detected) {
                overlayPill.textContent = "No Hand Detected";
                statusText.textContent = data.message || "No hand detected in frame.";
                signBadge.innerHTML = "&mdash;";
                confPercentText.textContent = "0.0%";
                confBar.style.width = "0%";
                topCandidatesEl.textContent = "Show your hand clearly inside the frame";
                handPreviewContainer.innerHTML = "<span>No Hand ROI</span>";
                manualCommitBtn.disabled = true;
                lastLiveSign = null;
                handClearedSinceCommit = true;
                resetStability();
                return;
            }

            if (data.hand_preview) {
                handPreviewContainer.innerHTML = `<img src="${data.hand_preview}" alt="Detected hand ROI">`;
            }

            const confPct = Number(data.confidence_percent || 0);
            confPercentText.textContent = `${confPct.toFixed(1)}%`;
            confBar.style.width = `${Math.min(100, Math.max(0, confPct))}%`;

            if (Array.isArray(data.top_predictions) && data.top_predictions.length > 0) {
                topCandidatesEl.textContent = data.top_predictions
                    .map((item) => `${item.sign} (${Number(item.confidence_percent).toFixed(0)}%)`)
                    .join("  •  ");
            }

            if (!data.confident) {
                overlayPill.textContent = "Low Confidence";
                statusText.textContent = data.message || "Confidence below cutoff — hold gesture steady.";
                signBadge.textContent = data.predicted_sign || "?";
                manualCommitBtn.disabled = !data.predicted_sign;
                lastLiveSign = data.predicted_sign || null;
                resetStability();
                return;
            }

            const sign = data.predicted_sign;
            lastLiveSign = sign;
            manualCommitBtn.disabled = false;
            signBadge.textContent = sign;
            overlayPill.textContent = `Detected: ${sign} (${confPct.toFixed(0)}%)`;
            statusText.textContent = `Recognized '${sign}'`;

            // Smoothing & anti-repeat confirmation
            if (sign === candidateSign) {
                candidateCount += 1;
            } else {
                candidateSign = sign;
                candidateCount = 1;
                if (sign !== lastCommittedSign) {
                    handClearedSinceCommit = true;
                }
            }

            const displayCount = Math.min(candidateCount, REQUIRED_STABLE_FRAMES);
            stabilityBadge.textContent = `Stability: ${displayCount}/${REQUIRED_STABLE_FRAMES}`;

            if (autoAppendToggle.checked && candidateCount >= REQUIRED_STABLE_FRAMES) {
                const canAutoCommit = sign !== lastCommittedSign || handClearedSinceCommit;
                if (canAutoCommit) {
                    const modified = applySignToSentence(sign);
                    lastCommittedSign = sign;
                    handClearedSinceCommit = false;
                    candidateCount = 0;
                    stabilityBadge.textContent = "Confirmed!";
                    if (modified) {
                        window.SignSpeak.showToast(`Added '${sign}'`, "success");
                        persistConfirmedPrediction(frameDataUrl);
                        if (autoSpeakToggle && autoSpeakToggle.checked && "speechSynthesis" in window) {
                            window.speechSynthesis.speak(new SpeechSynthesisUtterance(sign));
                        }
                    }
                } else {
                    statusText.textContent = `Held '${sign}' (lower hand or sign next letter to continue)`;
                }
            }
        } catch (err) {
            if (err.status === 503) {
                showError(err.message);
                stopCamera();
            } else {
                statusText.textContent = err.message || "Prediction error.";
            }
        } finally {
            inFlight = false;
        }
    }

    async function startCamera() {
        clearError();
        if (!modelLoaded) {
            await checkModelStatus();
            if (!modelLoaded) {
                return;
            }
        }

        try {
            await webcam.start();
            videoEl.style.display = "block";
            placeholderEl.style.display = "none";
            startBtn.disabled = true;
            stopBtn.disabled = false;
            cameraStatusBadge.className = "badge badge-success";
            cameraStatusBadge.textContent = "Camera Live";
            overlayPill.textContent = "Scanning...";
            statusText.textContent = "Scanning frames for hand gestures...";

            loopTimer = setInterval(processFrame, CAPTURE_INTERVAL_MS);
        } catch (err) {
            showError(`Unable to access webcam: ${err.message}`);
            cameraStatusBadge.className = "badge badge-danger";
            cameraStatusBadge.textContent = "Camera Error";
        }
    }

    function stopCamera() {
        if (loopTimer) {
            clearInterval(loopTimer);
            loopTimer = null;
        }
        webcam.stop();
        videoEl.style.display = "none";
        placeholderEl.style.display = "block";
        startBtn.disabled = false;
        stopBtn.disabled = true;
        manualCommitBtn.disabled = true;
        cameraStatusBadge.className = "badge badge-blue";
        cameraStatusBadge.textContent = "Camera Off";
        overlayPill.textContent = "Idle";
        statusText.textContent = "Camera stopped.";
        resetStability();
    }

    startBtn.addEventListener("click", startCamera);
    stopBtn.addEventListener("click", stopCamera);

    manualCommitBtn.addEventListener("click", () => {
        if (!lastLiveSign) return;
        const modified = applySignToSentence(lastLiveSign);
        lastCommittedSign = lastLiveSign;
        handClearedSinceCommit = false;
        if (modified) {
            window.SignSpeak.showToast(`Committed '${lastLiveSign}'`, "success");
            persistConfirmedPrediction(lastLiveFrameDataUrl);
        }
    });

    thresholdSlider.addEventListener("input", () => {
        thresholdLabel.textContent = `${thresholdSlider.value}%`;
    });

    addSpaceBtn.addEventListener("click", () => {
        sentenceBox.value += " ";
    });

    deleteCharBtn.addEventListener("click", () => {
        sentenceBox.value = sentenceBox.value.slice(0, -1);
    });

    clearTextBtn.addEventListener("click", () => {
        sentenceBox.value = "";
        lastCommittedSign = null;
        handClearedSinceCommit = true;
        window.SignSpeak.showToast("Sentence cleared.");
    });

    copyTextBtn.addEventListener("click", async () => {
        const text = sentenceBox.value;
        if (!text) {
            window.SignSpeak.showToast("Nothing to copy yet.", "error");
            return;
        }
        try {
            await navigator.clipboard.writeText(text);
            window.SignSpeak.showToast("Copied text to clipboard!", "success");
        } catch (_) {
            sentenceBox.select();
            document.execCommand("copy");
            window.SignSpeak.showToast("Copied text to clipboard!", "success");
        }
    });

    speakTextBtn.addEventListener("click", () => {
        const text = sentenceBox.value.trim();
        if (!text) {
            window.SignSpeak.showToast("Enter or recognize some text first.", "error");
            return;
        }
        if (!("speechSynthesis" in window)) {
            window.SignSpeak.showToast("Text-to-speech is not supported in this browser.", "error");
            return;
        }
        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(text);
        window.speechSynthesis.speak(utterance);
    });

    window.addEventListener("beforeunload", stopCamera);
    document.addEventListener("DOMContentLoaded", checkModelStatus);
})();
