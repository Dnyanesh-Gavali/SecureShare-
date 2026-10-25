
document.addEventListener("DOMContentLoaded", () => {
    async function loadDacFiles() {
        const select = document.getElementById('dac-file');
        if (!select) return;

        try {
            const response = await fetch('/api/files', {
                credentials: 'same-origin'
            });

            const data = await response.json();

            if (!response.ok || data.status !== 'success') {
                throw new Error(data.message || 'Could not load files');
            }

            select.replaceChildren();

            const placeholder = document.createElement('option');
            placeholder.value = '';
            placeholder.textContent = 'Select a file';
            placeholder.disabled = true;
            placeholder.selected = true;
            select.appendChild(placeholder);

            data.files.forEach(file => {
                const option = document.createElement('option');
                option.value = file.file_id;
                option.textContent = file.filename;
                select.appendChild(option);
            });

        } catch (error) {
            console.error('Failed to load DAC files:', error);
            select.replaceChildren();

            const option = document.createElement('option');
            option.value = '';
            option.textContent = 'Could not load files';
            select.appendChild(option);
        }
    }
    const nav = document.getElementById("sidebar-nav");
    const main = document.querySelector("main");

    if (!nav || !main) {
        console.error("DAC: sidebar-nav or main not found");
        return;
    }

    const navItem = document.createElement("li");
    navItem.innerHTML = `
        <a href="#" data-target="dac-section">DAC Permissions</a>
    `;
    nav.appendChild(navItem);

    const section = document.createElement("section");
    section.id = "dac-section";
    section.className = "view-section";
    section.style.display = "none";

    section.innerHTML = `
        <h1>DAC Permission Management</h1>
        <p style="color:gray;margin-bottom:24px">
            Grant and revoke file access dynamically.
        </p>

        <div class="metric-card" style="margin-bottom:24px">
            <h2>Grant File Permission</h2>

            <form id="dac-form">
                <label>Select File</label>
                <select id="dac-file" required>
                    <option value="">Loading files...</option>
                </select>

                <label>Recipient Email</label>
                <input
                    id="dac-email"
                    type="email"
                    placeholder="user@company.com"
                    required
                >

                <label>Permission Type</label>
                <select id="dac-type">
                    <option value="VIEW">VIEW</option>
                    <option value="DOWNLOAD">DOWNLOAD</option>
                    <option value="EDIT">EDIT</option>
                    <option value="SHARE">SHARE</option>
                </select>

                <label>Expiration (Optional)</label>
                <input id="dac-expiry" type="datetime-local">

                <button type="submit" class="btn-primary">
                    Grant Permission
                </button>
            </form>
        </div>

        <div class="metric-card">
            <h2>Existing DAC Permissions</h2>
            <p id="dac-message"></p>

            <div style="overflow-x:auto">
                <table class="dac-table">
                    <thead>
                        <tr>
                            <th>User</th>
                            <th>Email</th>
                            <th>Permission</th>
                            <th>Expiration</th>
                            <th>Action</th>
                        </tr>
                    </thead>
                    <tbody id="dac-table-body"></tbody>
                </table>
            </div>
        </div>
    `;

    main.appendChild(section);
    loadDacFiles();
    const fileSelect = document.getElementById("dac-file");
    const tableBody = document.getElementById("dac-table-body");
    const message = document.getElementById("dac-message");

    async function api(url, options = {}) {
        const response = await fetch(url, {
            credentials: "same-origin",
            ...options
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Request failed");
        }

        return data;
    }

    async function loadPermissions() {
        const fileId = fileSelect.value;
        if (!fileId) {
            message.textContent = "Select a file to view permissions.";
            tableBody.replaceChildren();
            return;
        }
        message.textContent = "Loading permissions...";
        tableBody.replaceChildren();

        try {
            const data = await api(
                `/api/files/${fileId}/permissions`
            );

            if (!data.permissions.length) {
                message.textContent = "No permissions granted yet.";
                return;
            }

            message.textContent = "";

            data.permissions.forEach(permission => {
                const row = document.createElement("tr");

                const values = [
                    permission.grantee_name,
                    permission.grantee_email,
                    permission.permission_type.toUpperCase(),
                    permission.expires_at || "Never"
                ];

                values.forEach(value => {
                    const td = document.createElement("td");
                    td.textContent = value;
                    row.appendChild(td);
                });

                const action = document.createElement("td");
                const button = document.createElement("button");

                button.textContent = "Revoke";
                button.className = "dac-revoke";
                button.type = "button";

                button.addEventListener("click", async () => {
                    if (!confirm("Revoke this permission?")) return;

                    try {
                        await api(
                            `/api/files/${fileId}/permissions/${permission.permission_id}`,
                            { method: "DELETE" }
                        );

                        alert("Permission revoked successfully");
                        await loadPermissions();

                    } catch (error) {
                        alert(error.message, true);
                    }
                });

                action.appendChild(button);
                row.appendChild(action);
                tableBody.appendChild(row);
            });

        } catch (error) {
            message.textContent = error.message;
        }
    }

    document.getElementById("dac-form")
        .addEventListener("submit", async event => {
            event.preventDefault();

            const fileId = fileSelect.value;
            const email = document.getElementById("dac-email").value.trim();
            const permissionType = document.getElementById("dac-type").value;
            const expiry = document.getElementById("dac-expiry").value;

            const payload = {
                email: email,
                permission_type: permissionType
            };

            if (expiry) {
                payload.expires_at = expiry;
            }

            try {
                await api(
                    `/api/files/${fileId}/permissions`,
                    {
                        method: "POST",
                        headers: {
                            "Content-Type": "application/json"
                        },
                        body: JSON.stringify(payload)
                    }
                );

                alert("DAC permission granted successfully");

                document.getElementById("dac-email").value = "";
                document.getElementById("dac-expiry").value = "";

                await loadPermissions();

            } catch (error) {
                alert(`Failed to grant permission: ${error.message}`, true);
                console.error("DAC grant error:", error);
            }
        });

    fileSelect.addEventListener("change", loadPermissions);

    navItem.querySelector("a").addEventListener(
        "click",
        event => {
            event.preventDefault();
            event.stopImmediatePropagation();

            document.querySelectorAll("#sidebar-nav li")
                .forEach(item => item.classList.remove("active"));

            navItem.classList.add("active");

            document.querySelectorAll(".view-section")
                .forEach(view => {
                    view.classList.remove("active");
                    view.style.display = "none";
                });

            section.classList.add("active");
            section.style.display = "block";

            loadPermissions();
        },
        true
    );

    document.querySelectorAll(
        '#sidebar-nav a:not([data-target="dac-section"])'
    ).forEach(link => {
        link.addEventListener("click", () => {
            section.classList.remove("active");
            section.style.display = "none";

            document.querySelectorAll(".view-section.active")
                .forEach(view => {
                    view.style.display = "";
                });
        });
    });
});
