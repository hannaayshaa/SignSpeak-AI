/**
 * SignSpeak AI — Shared UI helpers, navigation, toasts, and API fetch wrapper.
 */

window.SignSpeak = (() => {
    function showToast(message, type = "info") {
        let container = document.getElementById("toast-container");
        if (!container) {
            container = document.createElement("div");
            container.id = "toast-container";
            container.className = "toast-container";
            document.body.appendChild(container);
        }

        const toast = document.createElement("div");
        toast.className = "toast";
        if (type === "error") {
            toast.style.borderColor = "rgba(239, 68, 68, 0.55)";
        } else if (type === "success") {
            toast.style.borderColor = "rgba(34, 197, 94, 0.55)";
        }
        toast.textContent = message;
        container.appendChild(toast);

        setTimeout(() => {
            toast.style.opacity = "0";
            toast.style.transition = "opacity 0.25s ease";
            setTimeout(() => toast.remove(), 250);
        }, 3000);
    }

    async function apiFetch(url, options = {}) {
        const defaultHeaders = {
            "Content-Type": "application/json",
            Accept: "application/json",
        };
        const mergedOptions = {
            credentials: "same-origin",
            ...options,
            headers: {
                ...defaultHeaders,
                ...(options.headers || {}),
            },
        };

        const response = await fetch(url, mergedOptions);
        let data = {};
        try {
            data = await response.json();
        } catch (_) {
            data = { success: false, error: `Unexpected server response (${response.status})` };
        }

        if (!response.ok) {
            const err = new Error(data.error || `Request failed with status ${response.status}`);
            err.status = response.status;
            err.data = data;
            throw err;
        }
        return data;
    }

    function escapeHtml(text) {
        const div = document.createElement("div");
        div.textContent = text == null ? "" : String(text);
        return div.innerHTML;
    }

    document.addEventListener("DOMContentLoaded", () => {
        const navbar = document.getElementById("main-navbar");
        const navToggle = document.getElementById("nav-toggle");
        if (navbar && navToggle) {
            navToggle.addEventListener("click", () => {
                navbar.classList.toggle("nav-open");
            });
        }

        const sidebar = document.getElementById("app-sidebar");
        const sidebarToggle = document.getElementById("sidebar-toggle");
        if (sidebar && sidebarToggle) {
            sidebarToggle.addEventListener("click", () => {
                sidebar.classList.toggle("open");
            });
            document.addEventListener("click", (e) => {
                if (sidebar.classList.contains("open") && !sidebar.contains(e.target) && !sidebarToggle.contains(e.target)) {
                    sidebar.classList.remove("open");
                }
            });
        }

        const bellBtn = document.getElementById("notif-bell-btn");
        const notifPop = document.getElementById("notif-popover");
        if (bellBtn && notifPop) {
            bellBtn.addEventListener("click", (e) => {
                e.stopPropagation();
                notifPop.classList.toggle("open");
            });
            document.addEventListener("click", () => notifPop.classList.remove("open"));
        }

        const logoutBtn = document.getElementById("logout-btn");
        if (logoutBtn) {
            logoutBtn.addEventListener("click", async (e) => {
                e.preventDefault();
                try {
                    await apiFetch("/api/logout", { method: "POST" });
                } catch (_) {
                    // Fallback to GET /logout
                }
                window.location.href = "/";
            });
        }
    });

    return {
        showToast,
        apiFetch,
        escapeHtml,
    };
})();
