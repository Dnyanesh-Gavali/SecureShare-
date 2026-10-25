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
            setTimeout(() => window.location.href = 'login.html', 1500); // Delay so user reads toast
        });
    }

    const loginForm = document.getElementById('login-form');
    if (loginForm) {
        loginForm.addEventListener('submit', (e) => {
            e.preventDefault();

            const email = document.getElementById('email').value;
            const password = document.getElementById('password').value;

            const users = JSON.parse(localStorage.getItem('secureShareUsers')) || [];
            const validUser = users.find(user => user.email === email && user.password === password);

            if (validUser) {
                localStorage.setItem('currentUser', JSON.stringify(validUser));
                window.location.href = 'index.html';
            } else {
                showToast("Invalid email or password. Please try again.", true);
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
                window.location.href = 'login.html';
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
});