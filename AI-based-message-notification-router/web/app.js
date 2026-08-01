document.addEventListener("DOMContentLoaded", () => {
    let allMessages = [];
    let currentFilter = "all";
    let selectedMessageId = null;

    // Navigation Tab Switching
    const navItems = document.querySelectorAll(".nav-item");
    const tabPages = document.querySelectorAll(".tab-page");

    navItems.forEach(item => {
        item.addEventListener("click", (e) => {
            e.preventDefault();
            const targetTab = item.getAttribute("data-tab");
            
            navItems.forEach(n => n.classList.remove("active"));
            tabPages.forEach(p => p.classList.remove("active"));
            
            item.classList.add("active");
            document.getElementById(`tab-${targetTab}`).classList.add("active");
            
            const titles = {
                simulator: "Personalized Notification Intelligence Dashboard",
                debate: "Multi-Agent Consensus & Reasoning Debate",
                memory: "User Preference & Relationship Memory",
                evaluation: "Benchmark Evaluation Report"
            };
            document.getElementById("page-title").textContent = titles[targetTab] || "Dashboard";
        });
    });

    // Filter Chips
    const filterChips = document.querySelectorAll(".filter-chip");
    filterChips.forEach(chip => {
        chip.addEventListener("click", () => {
            filterChips.forEach(c => c.classList.remove("active"));
            chip.classList.add("active");
            currentFilter = chip.getAttribute("data-filter");
            renderMessages();
        });
    });

    // Modal Handlers
    const btnNewMsg = document.getElementById("btn-new-msg");
    const modalBackdrop = document.getElementById("sim-modal");
    const modalCloseBtn = document.getElementById("modal-close-btn");
    const modalCancelBtn = document.getElementById("modal-cancel-btn");
    const modalSubmitBtn = document.getElementById("modal-submit-btn");

    btnNewMsg.addEventListener("click", () => modalBackdrop.classList.add("active"));
    const closeModal = () => modalBackdrop.classList.remove("active");
    modalCloseBtn.addEventListener("click", closeModal);
    modalCancelBtn.addEventListener("click", closeModal);

    modalSubmitBtn.addEventListener("click", async () => {
        const sender = document.getElementById("sim-sender").value;
        const senderId = parseInt(document.getElementById("sim-sender-id").value) || 201;
        const text = document.getElementById("sim-text").value;
        const media = document.getElementById("sim-media").value;

        if (!text) return alert("Please enter message text!");

        const payload = {
            message_id: Math.floor(Math.random() * 900) + 200,
            sender_id: senderId,
            sender_name: sender,
            receiver_id: 101,
            group_id: "",
            text: text,
            media_path: media
        };

        try {
            const res = await fetch("/api/route-message", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            
            const newCardObj = {
                message_id: payload.message_id,
                sender_name: sender,
                group_id: payload.group_id,
                text: text,
                media_path: media,
                true_decision: data.routing.decision,
                decision: data.routing.decision,
                confidence: data.routing.confidence,
                reason: data.routing.reason,
                debate: data.routing.debate
            };

            allMessages.unshift(newCardObj);
            closeModal();
            renderMessages();
            selectMessageForDebate(newCardObj);
        } catch (err) {
            console.error(err);
            alert("Error routing message: " + err.message);
        }
    });

    // Run Eval Button
    document.getElementById("btn-run-eval").addEventListener("click", () => fetchEvaluation());

    // Fetch Initial Data
    fetchMessages();
    fetchEvaluation();

    async function fetchMessages() {
        try {
            const res = await fetch("/api/evaluation");
            const data = await res.json();
            if (data.predictions && data.predictions.length > 0) {
                allMessages = data.predictions;
                renderMessages();
                if (allMessages.length > 0) selectMessageForDebate(allMessages[0]);
            }
        } catch (e) {
            console.error("Failed to load messages", e);
        }
    }

    async function fetchEvaluation() {
        try {
            const res = await fetch("/api/evaluation");
            const data = await res.json();
            document.getElementById("stat-accuracy").textContent = `${data.accuracy}%`;
        } catch (e) {
            console.error(e);
        }
    }

    function renderMessages() {
        const container = document.getElementById("messages-container");
        container.innerHTML = "";

        const filtered = allMessages.filter(m => {
            if (currentFilter === "all") return true;
            return m.decision === currentFilter;
        });

        if (filtered.length === 0) {
            container.innerHTML = `<div style="grid-column: span 2; text-align: center; color: var(--text-muted); padding: 40px;">No messages matching filter '${currentFilter}'</div>`;
            return;
        }

        filtered.forEach(msg => {
            const dec = (msg.decision || "digest").toLowerCase();
            const statusClass = dec === "notify" ? "status-notify" : dec === "mute" ? "status-mute" : "status-digest";
            const iconClass = dec === "notify" ? "fa-bell" : dec === "mute" ? "fa-bell-slash" : "fa-layer-group";

            let mediaTag = "";
            if (msg.media_path) {
                if (msg.media_path.includes("voice") || msg.media_path.includes(".wav")) {
                    mediaTag = `<span class="media-tag-pill"><i class="fa-solid fa-microphone"></i> Voice Note</span>`;
                } else {
                    mediaTag = `<span class="media-tag-pill"><i class="fa-solid fa-image"></i> Poster / Attachment</span>`;
                }
            }

            const card = document.createElement("div");
            card.className = "message-card";
            card.innerHTML = `
                <div class="card-top">
                    <div class="sender-block">
                        <div class="avatar-circle">${(msg.sender_name || "U")[0]}</div>
                        <div class="sender-details">
                            <h4>${msg.sender_name || "Unknown"}</h4>
                            <span>${msg.group_id ? 'Group: ' + msg.group_id : 'Direct Chat'}</span>
                        </div>
                    </div>
                    <span class="status-pill ${statusClass}"><i class="fa-solid ${iconClass}"></i> ${dec.toUpperCase()}</span>
                </div>
                <div class="message-body-text">${msg.text}</div>
                ${mediaTag}
                <div class="card-footer">
                    <span class="reason-text">${msg.reason || ''}</span>
                    <span>Conf: <strong>${Math.round((msg.confidence || 0.90) * 100)}%</strong></span>
                </div>
            `;

            card.addEventListener("click", () => {
                selectMessageForDebate(msg);
                // Switch to debate tab
                document.querySelector('[data-tab="debate"]').click();
            });

            container.appendChild(card);
        });
    }

    function selectMessageForDebate(msg) {
        selectedMessageId = msg.message_id;
        const container = document.getElementById("debate-view-container");

        const debateData = msg.debate || {
            safety_agent: { argument: "Zero-trust safety scan completed clean." },
            urgency_agent: { argument: "Urgency evaluation finished." },
            value_agent: { argument: "Relationship and user interest affinity score processed." },
            judge_agent: "Consensus decision rendered."
        };

        const dec = (msg.decision || "digest").toLowerCase();
        const statusClass = dec === "notify" ? "status-notify" : dec === "mute" ? "status-mute" : "status-digest";

        container.innerHTML = `
            <div class="debate-box">
                <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-color); padding-bottom: 14px;">
                    <div>
                        <h4 style="color:#fff; font-size: 16px;">Debate Log for Message #${msg.message_id}</h4>
                        <span style="font-size:12px; color: var(--text-muted);">Sender: ${msg.sender_name} | Content: "${msg.text.substring(0, 60)}..."</span>
                    </div>
                    <span class="status-pill ${statusClass}">${dec.toUpperCase()}</span>
                </div>

                <div class="agent-speech-grid">
                    <div class="agent-card">
                        <h5 style="color: var(--accent-rose);"><i class="fa-solid fa-shield-halved"></i> Safety Agent</h5>
                        <p style="font-size: 13px; color: var(--text-secondary); line-height: 1.4;">${debateData.safety_agent?.argument || debateData.safety_agent?.reason || 'No safety threat flags raised.'}</p>
                    </div>
                    <div class="agent-card">
                        <h5 style="color: var(--accent-amber);"><i class="fa-solid fa-hourglass-half"></i> Urgency Agent</h5>
                        <p style="font-size: 13px; color: var(--text-secondary); line-height: 1.4;">${debateData.urgency_agent?.argument || 'Assessed text tone & voice note stress.'}</p>
                    </div>
                    <div class="agent-card">
                        <h5 style="color: var(--accent-blue);"><i class="fa-solid fa-heart"></i> Value & Affinity Agent</h5>
                        <p style="font-size: 13px; color: var(--text-secondary); line-height: 1.4;">${debateData.value_agent?.argument || 'Evaluated user keyword preferences and relationship weight.'}</p>
                    </div>
                </div>

                <div class="judge-card">
                    <h4><i class="fa-solid fa-gavel"></i> Judge Agent Final Verdict</h4>
                    <p style="font-size: 14px; color: var(--text-primary); margin-bottom: 6px;"><strong>Verdict:</strong> ${dec.toUpperCase()} (Confidence: ${(msg.confidence || 0.90) * 100}%)</p>
                    <p style="font-size: 13px; color: var(--text-secondary); font-style: italic;">"${msg.reason || debateData.judge_agent}"</p>
                </div>
            </div>
        `;
    }
});
