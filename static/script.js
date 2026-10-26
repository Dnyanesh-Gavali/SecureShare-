document.addEventListener("DOMContentLoaded", () => {

    // --- CUSTOM POP-UP (TOAST) FUNCTION ---
    function showToast(message, isError = false) {
        let container = document.getElementById('toast-container');
        if (!container) {
            container = document.createElement('div');
            container.id = 'toast-container';
            document.body.appendChild(container);
        }

        const toast = document.createElement('div');
        toast.className = `toast ${isError ? 'error' : 'success'}`;
        toast.innerText = message;
        container.appendChild(toast);

        // Animate in
        setTimeout(() => toast.classList.add('show'), 10);
        // Animate out and remove
        setTimeout(() => {
            toast.classList.remove('show');
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }

    // ==========================================
    // 1. AUTHENTICATION PAGES (Login & Register)
    // ==========================================

    const registerForm = document.getElementById('register-form');
    if (registerForm) {
        registerForm.addEventListener('submit', (e) => {
            e.preventDefault();

            const email = document.getElementById('email').value;
            const password = document.getElementById('password').value;
            const name = document.getElementById('fullname').value;
            const department = document.getElementById('department').options[document.getElementById('department').selectedIndex].text;

            const newUser = { name, email, password, department, role: "Employee" };
            let users = JSON.parse(localStorage.getItem('secureShareUsers')) || [];

            if (users.some(user => user.email === email)) {
                showToast("Email is already registered!", true); // Red error toast
                return;
            }

            users.push(newUser);
            localStorage.setItem('secureShareUsers', JSON.stringify(users));

            showToast("Account registered! Redirecting...", false); // Green success toast
            setTimeout(() => window.location.href = '/login', 1500);
                });
    }

    const loginForm = document.getElementById('login-form');
    if (loginForm) {
        loginForm.addEventListener('submit', async (e) => {
            e.preventDefault();

            const email = document.getElementById('email').value;
            const password = document.getElementById('password').value;

            try {
                // 1. Send the email and password to Flask
                const response = await fetch('/api/login', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ email: email, password: password })
                });

                const data = await response.json();

                // 2. Handle the server's response
                if (response.ok) {
                    // Flask successfully verified the hashed database password
                    showToast("Login successful! Redirecting...", false);
                    setTimeout(() => window.location.href = '/', 1000);
                } else {
                    // Invalid email or password
                    showToast(data.message || "Invalid credentials. Please try again.", true);
                }
            } catch (error) {
                showToast("Cannot connect to the server.", true);
            }
        });
    }
    // ==========================================
    // 2. DASHBOARD PAGE (Index)
    // ==========================================

    const tableBody = document.getElementById('file-table-body');
    if (tableBody) {
        // Populate Metrics
        document.getElementById('metric-files').textContent = mockData.stats.totalFiles;
        document.getElementById('metric-users').textContent = mockData.stats.activeUsers;
        document.getElementById('metric-perms').textContent = mockData.stats.permissionsGranted;

        // Retrieve the logged-in user from localStorage, fallback to mockData if directly opening page
        const activeUser = JSON.parse(localStorage.getItem('currentUser')) || mockData.currentUser;

        // Populate User Profile & Logout Button
        const userContainer = document.getElementById('current-user-display');
        if (userContainer) {
            userContainer.innerHTML = `
                <div style="margin-top: auto; border-top: 1px solid var(--border-color); padding-top: 1rem;">
                    <p style="font-weight: 600; color: var(--text-primary);">${activeUser.name || 'Admin User'}</p>
                    <p style="color: var(--text-secondary); font-size: 0.8rem; margin-bottom: 15px;">${activeUser.department || 'Admin'} | ${activeUser.email}</p>
                    <button id="logout-btn" style="background-color: rgba(255, 59, 48, 0.1); color: var(--tag-high); border: none; padding: 0.6rem; border-radius: 8px; font-weight: 600; width: 100%; cursor: pointer; transition: background 0.2s;">
                        Sign Out
                    </button>
                </div>
            `;
            // Attach event listener to the logout button
            document.getElementById('logout-btn').addEventListener('click', () => {
                localStorage.removeItem('currentUser');
                window.location.href = '/login';
            });
        }

        // Render File Table
        mockData.files.forEach(file => {
            const row = document.createElement('tr');

            // Determine tag class based on classification
            const tagClass = file.classification.toLowerCase();

            row.innerHTML = `
                <td style="font-weight: 500;">📄 ${file.filename}</td>
                <td>${file.department}</td>
                <td><span class="tag ${tagClass}">${file.classification}</span></td>
                <td><span class="tag ${tagClass}">${file.clearance}</span></td>
                <td style="color: var(--text-secondary);">${file.owner}</td>
                <td>
                    <button style="background:var(--accent-blue); border:none; color:white; padding: 6px 12px; border-radius: 6px; font-weight: 500; cursor:pointer; margin-right: 8px; box-shadow: 0 2px 5px rgba(0,122,255,0.3);">Download</button>
                    <button style="background:transparent; border:1px solid var(--accent-blue); color:var(--accent-blue); padding: 5px 11px; border-radius: 6px; font-weight: 500; cursor:pointer;">Share</button>
                </td>
            `;
            tableBody.appendChild(row);
        });
    }

    // 4. Render Departments Grid
    const deptGrid = document.getElementById('departments-grid');
    if (deptGrid && mockData.departments) {
        mockData.departments.forEach(dept => {
            deptGrid.innerHTML += `
                    <div class="metric-card">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
                            <h3 style="margin: 0; font-size: 1.5rem;">${dept.name}</h3>
                            <span class="tag low">${dept.status}</span>
                        </div>
                        <p style="color: var(--text-primary); margin-bottom: 0.5rem;"><strong>Head:</strong> ${dept.head}</p>
                        <p style="color: var(--text-primary); margin-bottom: 0.5rem;"><strong>Active Users:</strong> ${dept.users}</p>
                        <p style="color: var(--tag-high); font-size: 0.85rem; font-weight: 500; margin-top: 1rem; padding-top: 1rem; border-top: 1px solid var(--border-color);">
                            🔒 MAC: ${dept.mac_policy}
                        </p>
                    </div>
                `;
        });
    }

    // 5. Render Audit Logs Table
    const auditBody = document.getElementById('audit-table-body');
    if (auditBody && mockData.auditLogs) {
        mockData.auditLogs.forEach(log => {
            const resultClass = log.result === "Success" ? "low" : "high"; // low = Green, high = Red in our CSS

            auditBody.innerHTML += `
                    <tr>
                        <td style="color: var(--text-secondary);">#${log.log_id}</td>
                        <td>${log.time}</td>
                        <td style="font-weight: 500;">${log.actor}</td>
                        <td>${log.action}</td>
                        <td><span class="tag ${resultClass}">${log.result}</span></td>
                    </tr>
                `;
        });
    }

    // ==========================================
    // 3. SPA ROUTING (Sidebar Navigation)
    // ==========================================
    const navLinks = document.querySelectorAll('#sidebar-nav li a');
    const viewSections = document.querySelectorAll('.view-section');

    navLinks.forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault(); // Prevent page reload

            // 1. Remove active state from all sidebar links
            document.querySelectorAll('#sidebar-nav li').forEach(li => li.classList.remove('active'));

            // 2. Add active state to the clicked link's parent <li>
            e.target.parentElement.classList.add('active');

            // 3. Hide all view sections
            viewSections.forEach(section => section.classList.remove('active'));

            // 4. Show the targeted view section
            const targetId = e.target.getAttribute('data-target');
            document.getElementById(targetId).classList.add('active');
        });
    });

    // ==========================================
    // 6. MODAL HANDLING (Upload & Share)
    // ==========================================
    const uploadModal = document.getElementById('upload-modal');
    const shareModal = document.getElementById('share-modal');
    
    // Open Upload Modal
    const uploadBtn = document.getElementById('upload-btn');
    if (uploadBtn) {
        uploadBtn.addEventListener('click', () => {
            uploadModal.classList.add('active');
        });
    }

    // Open Share Modal (Event delegation for dynamically generated buttons)
    if (tableBody) {
        tableBody.addEventListener('click', (e) => {
            if (e.target.innerText === 'Share') {
                shareModal.classList.add('active');
                // You could extract the filename here to show in the modal
            }
            if (e.target.innerText === 'Download') {
                showToast("Initiating secure download...", false);
            }
        });
    }

    // Close Modals
    document.getElementById('close-upload')?.addEventListener('click', () => uploadModal.classList.remove('active'));
    document.getElementById('close-share')?.addEventListener('click', () => shareModal.classList.remove('active'));

    // Close Modals if clicking outside the card
    window.addEventListener('click', (e) => {
        if (e.target === uploadModal) uploadModal.classList.remove('active');
        if (e.target === shareModal) shareModal.classList.remove('active');
    });

    // Handle Upload Submission
    const uploadForm = document.getElementById('upload-form');
    if (uploadForm) {
        uploadForm.addEventListener('submit', (e) => {
            e.preventDefault();
            // In reality, this would use fetch() with FormData
            showToast("File encrypted and uploaded successfully!", false);
            uploadModal.classList.remove('active');
            uploadForm.reset();
        });
    }

    // Handle Share Submission
    const shareForm = document.getElementById('share-form');
    if (shareForm) {
        shareForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const grantee = document.getElementById('share-email').value;
            // In reality, this would send a POST request to update the file_permissions table
            showToast(`Access granted to ${grantee}`, false);
            shareModal.classList.remove('active');
            shareForm.reset();
        });
    }
});