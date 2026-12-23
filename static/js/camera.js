/**
 * SignSpeak AI — Browser Webcam Manager (WebRTC getUserMedia + Canvas Frame Capture)
 */

class WebcamManager {
    constructor(videoElement, canvasElement) {
        this.video = videoElement;
        this.canvas = canvasElement;
        this.ctx = canvasElement.getContext("2d");
        this.stream = null;
        this.isRunning = false;
    }

    async start() {
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            throw new Error("Webcam API is not supported in this browser or requires localhost/HTTPS.");
        }

        this.stream = await navigator.mediaDevices.getUserMedia({
            video: {
                width: { ideal: 640 },
                height: { ideal: 480 },
                facingMode: "user",
            },
            audio: false,
        });

        this.video.srcObject = this.stream;
        await this.video.play();
        this.isRunning = true;
    }

    stop() {
        if (this.stream) {
            this.stream.getTracks().forEach((track) => track.stop());
            this.stream = null;
        }
        this.video.srcObject = null;
        this.isRunning = false;
    }

    captureFrameDataUrl(quality = 0.85) {
        if (!this.isRunning || !this.video.videoWidth || !this.video.videoHeight) {
            return null;
        }
        this.canvas.width = this.video.videoWidth;
        this.canvas.height = this.video.videoHeight;
        // Mirror horizontally to match natural selfie preview
        this.ctx.save();
        this.ctx.scale(-1, 1);
        this.ctx.drawImage(this.video, -this.canvas.width, 0, this.canvas.width, this.canvas.height);
        this.ctx.restore();
        return this.canvas.toDataURL("image/jpeg", quality);
    }
}

window.WebcamManager = WebcamManager;
