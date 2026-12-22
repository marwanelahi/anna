(() => {
    "use strict";

    const API_BASE = "/api/v1";

    async function request(path, options = {}) {
        const response = await fetch(`${API_BASE}${path}`, {
            credentials: "same-origin",
            ...options,
            headers: {
                ...(options.body ? { "Content-Type": "application/json" } : {}),
                ...options.headers
            }
        });

        if (response.status === 401) {
            window.location.replace("/login");
            throw new Error("Your session has expired. Please sign in again.");
        }

        if (!response.ok) {
            let message = `Request failed (${response.status}).`;

            try {
                const data = await response.json();
                if (typeof data.detail === "string") {
                    message = data.detail;
                }
            } catch {
                // Keep the generic HTTP error.
            }

            throw new Error(message);
        }

        return response;
    }

    async function getJSON(path) {
        const response = await request(path);
        return response.json();
    }

    async function sendJSON(path, data) {
        const response = await request(path, {
            method: "POST",
            body: JSON.stringify(data)
        });
        return response.json();
    }

    window.AnnaAPI = Object.freeze({
        login(password) {
            return sendJSON("/auth/login", { password });
        },

        logout() {
            return sendJSON("/auth/logout", {});
        },

        sendChat(text, chatId = "") {
            return sendJSON("/chat", { text, chat_id: chatId });
        },

        listChats() {
            return getJSON("/chats");
        },

        getChat(chatId) {
            return getJSON(`/chats/${encodeURIComponent(chatId)}`);
        },

        async deleteChat(chatId) {
            const response = await request(
                `/chats/${encodeURIComponent(chatId)}`,
                { method: "DELETE" }
            );
            return response.json();
        },

        async speak(text, chatId = "") {
            const response = await request("/voice/speak", {
                method: "POST",
                body: JSON.stringify({ text, chat_id: chatId })
            });
            return response.blob();
        }
    });
})();
