(() => {
    "use strict";

    const $ = (selector) => document.querySelector(selector);

    const elements = {
        sidebar: $("#sidebar"),
        backdrop: $("#sidebar-backdrop"),
        openSidebar: $("#open-sidebar"),
        closeSidebar: $("#close-sidebar"),
        newChat: $("#new-chat"),
        home: $("#home-button"),
        workspace: $("#workspace-button"),
        workspaceMenu: $("#workspace-menu"),
        logout: $("#logout-button"),
        voiceToggle: $("#voice-toggle"),
        voiceIcon: $("#voice-icon"),
        voiceLabel: $("#voice-label"),
        history: $("#history-list"),
        welcome: $("#welcome-screen"),
        messages: $("#message-list"),
        conversation: $("#conversation-area"),
        input: $("#message-input"),
        send: $("#send-button"),
        pageLabel: $("#page-label")
    };

    let currentChatId = "";
    let sending = false;
    let voiceOn = true;
    let currentAudio = null;
    let speechGeneration = 0;

    function stopSpeech() {
        speechGeneration++;
        if (currentAudio) {
            currentAudio.pause();
            currentAudio = null;
        }
        elements.voiceLabel.textContent = voiceOn ? "VOICE ON" : "VOICE OFF";
    }

    async function speakReply(sentences) {
        if (!voiceOn || !Array.isArray(sentences)) return;

        const generation = speechGeneration;

        for (const sentence of sentences) {
            if (!voiceOn || generation !== speechGeneration) return;
            if (!String(sentence).trim()) continue;

            let url = "";

            try {
                const blob = await window.AnnaAPI.speak(sentence);
                if (!voiceOn || generation !== speechGeneration) return;

                url = URL.createObjectURL(blob);
                const audio = new Audio(url);
                currentAudio = audio;
                elements.voiceLabel.textContent = "SPEAKING";

                await new Promise((resolve, reject) => {
                    audio.onended = resolve;
                    audio.onpause = resolve;
                    audio.onerror = () => reject(new Error("Audio playback failed."));
                    audio.play().catch(reject);
                });
            } catch (error) {
                if (generation === speechGeneration) {
                    console.warn("Anna voice playback unavailable:", error);
                    elements.voiceLabel.textContent = "VOICE ON";
                }
                return;
            } finally {
                if (url) URL.revokeObjectURL(url);
                if (currentAudio && currentAudio.src === url) {
                    currentAudio = null;
                }
            }

            if (voiceOn && generation === speechGeneration) {
                await new Promise(resolve => setTimeout(resolve, 600));
            }
        }

        if (generation === speechGeneration) {
            elements.voiceLabel.textContent = voiceOn ? "VOICE ON" : "VOICE OFF";
        }
    }

    function scrollToBottom() {
        elements.conversation.scrollTop = elements.conversation.scrollHeight;
    }

    function closeSidebar() {
        elements.sidebar.classList.remove("open");
        elements.backdrop.classList.remove("visible");
    }

    function openSidebar() {
        elements.sidebar.classList.add("open");
        elements.backdrop.classList.add("visible");
    }

    function showWelcome() {
        elements.welcome.classList.remove("hidden");
        elements.messages.classList.remove("visible");
        elements.messages.replaceChildren();
        elements.pageLabel.textContent = "Workspace";
    }

    function showMessages() {
        elements.welcome.classList.add("hidden");
        elements.messages.classList.add("visible");
        elements.pageLabel.textContent = "Conversation";
    }

    function createMessage(role, content) {
        const row = document.createElement("article");
        row.className = `message-row ${role === "user" ? "user" : "assistant"}`;

        const avatar = document.createElement("div");
        avatar.className = "message-avatar";
        avatar.textContent = role === "user" ? "Y" : "A";
        avatar.setAttribute("aria-hidden", "true");

        const bubble = document.createElement("div");
        bubble.className = "message-content";

        const paragraph = document.createElement("p");
        paragraph.textContent = String(content ?? "");
        bubble.appendChild(paragraph);

        row.append(avatar, bubble);
        return row;
    }

    function addMessage(role, content) {
        const row = createMessage(role, content);
        elements.messages.appendChild(row);
        scrollToBottom();
        return row;
    }

    function addTypingIndicator() {
        const row = document.createElement("article");
        row.className = "message-row assistant";
        row.id = "anna-typing";

        const avatar = document.createElement("div");
        avatar.className = "message-avatar";
        avatar.textContent = "A";

        const indicator = document.createElement("div");
        indicator.className = "message-content typing-indicator";
        indicator.textContent = "•••";

        row.append(avatar, indicator);
        elements.messages.appendChild(row);
        scrollToBottom();
    }

    function removeTypingIndicator() {
        $("#anna-typing")?.remove();
    }

    async function refreshHistory() {
        try {
            const chats = await window.AnnaAPI.listChats();
            elements.history.replaceChildren();

            if (!Array.isArray(chats) || chats.length === 0) {
                const empty = document.createElement("div");
                empty.className = "history-empty";
                empty.textContent = "Your conversations will appear here.";
                elements.history.appendChild(empty);
                return;
            }

            chats.forEach((chat) => {
                const button = document.createElement("button");
                button.className = "history-item";
                button.type = "button";
                button.classList.toggle("selected", chat.id === currentChatId);

                const icon = document.createElement("span");
                icon.className = "history-item-icon";
                icon.textContent = "◇";

                const title = document.createElement("span");
                title.textContent = chat.title || "New conversation";
                title.title = title.textContent;

                button.append(icon, title);
                button.addEventListener("click", () => loadChat(chat.id));
                elements.history.appendChild(button);
            });
        } catch (error) {
            console.error("Unable to load conversation history:", error);
        }
    }

    async function loadChat(chatId) {
        if (sending) return;

        stopSpeech();
        try {
            const chat = await window.AnnaAPI.getChat(chatId);

            currentChatId = chatId;
            elements.messages.replaceChildren();
            showMessages();

            if (Array.isArray(chat.messages)) {
                chat.messages.forEach((message) => {
                    addMessage(message.role, message.content);
                });
            }

            elements.pageLabel.textContent = chat.title || "Conversation";
            await refreshHistory();
            closeSidebar();
            scrollToBottom();
        } catch (error) {
            addMessage("assistant", `Unable to open this conversation: ${error.message}`);
            showMessages();
        }
    }

    function newChat() {
        if (sending) return;

        stopSpeech();
        elements.workspaceMenu.classList.add("hidden");
        elements.workspace.setAttribute("aria-expanded", "false");
        currentChatId = "";
        elements.messages.replaceChildren();
        elements.history.querySelectorAll(".history-item").forEach((item) => {
            item.classList.remove("selected");
        });

        elements.input.value = "";
        resizeInput();
        showWelcome();
        closeSidebar();
        elements.input.focus();
    }

    function resizeInput() {
        elements.input.style.height = "auto";
        elements.input.style.height =
            `${Math.min(elements.input.scrollHeight, 170)}px`;
        elements.send.disabled = !elements.input.value.trim() || sending;
    }

    async function sendMessage(text) {
        const message = String(text || "").trim();

        if (!message || sending) return;

        sending = true;
        stopSpeech();
        elements.input.value = "";
        resizeInput();
        elements.send.disabled = true;

        showMessages();
        addMessage("user", message);
        addTypingIndicator();

        try {
            const result = await window.AnnaAPI.sendChat(message, currentChatId);

            removeTypingIndicator();

            if (result.chat_id) {
                currentChatId = result.chat_id;
            }

            addMessage("assistant", result.reply || "Anna returned an empty response.");
            await refreshHistory();
            await speakReply(result.speech);
        } catch (error) {
            removeTypingIndicator();
            addMessage("assistant", `Something went wrong: ${error.message}`);
        } finally {
            sending = false;
            resizeInput();
            elements.input.focus();
        }
    }

    elements.send.addEventListener("click", () => {
        sendMessage(elements.input.value);
    });

    elements.input.addEventListener("input", resizeInput);

    elements.input.addEventListener("keydown", (event) => {
        if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            sendMessage(elements.input.value);
        }
    });

    elements.newChat.addEventListener("click", newChat);
    elements.home.addEventListener("click", newChat);
    elements.openSidebar.addEventListener("click", openSidebar);
    elements.closeSidebar.addEventListener("click", closeSidebar);
    elements.backdrop.addEventListener("click", closeSidebar);

    document.querySelectorAll(".suggestion-card").forEach((card) => {
        card.addEventListener("click", () => {
            sendMessage(card.dataset.prompt);
        });
    });

    elements.workspace.addEventListener("click", () => {
        const isOpen = elements.workspaceMenu.classList.toggle("hidden") === false;
        elements.workspace.setAttribute("aria-expanded", String(isOpen));
    });

    elements.voiceToggle.addEventListener("click", () => {
        voiceOn = !voiceOn;
        elements.voiceToggle.setAttribute("aria-pressed", String(voiceOn));
        elements.voiceLabel.textContent = voiceOn ? "VOICE ON" : "VOICE OFF";
        elements.voiceIcon.textContent = voiceOn ? "◖))" : "◖×";

        if (!voiceOn) stopSpeech();
    });

    document.addEventListener("click", (event) => {
        if (!elements.workspace.contains(event.target) &&
            !elements.workspaceMenu.contains(event.target)) {
            elements.workspaceMenu.classList.add("hidden");
            elements.workspace.setAttribute("aria-expanded", "false");
        }
    });

    elements.logout.addEventListener("click", async () => {
        elements.logout.disabled = true;

        try {
            await window.AnnaAPI.logout();
            window.location.replace("/login");
        } catch (error) {
            elements.logout.disabled = false;
            console.error("Logout failed:", error);
            alert("Unable to log out. Please try again.");
        }
    });

    document.addEventListener("keydown", (event) => {
        if (
            event.key.toLowerCase() === "n" &&
            !event.ctrlKey &&
            !event.metaKey &&
            !event.altKey &&
            !["INPUT", "TEXTAREA"].includes(document.activeElement.tagName)
        ) {
            newChat();
        }

        if (event.key === "Escape") closeSidebar();
    });

    refreshHistory();
})();
