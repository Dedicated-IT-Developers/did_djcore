document.getElementById("loginForm").addEventListener("submit", async function(e) {
    e.preventDefault();
    
    const btn = document.getElementById('loginBtn');
    btn.disabled = true;
    
    const email = document.getElementById("email").value;
    const password = document.getElementById("password").value;

    try {
        const response = await fetch("/api/auth/login/", {
                method: "POST",
                headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                email: email,
                password: password
            })
        });

        const data = await response.json();

        // Save token if success
        if (data.access) {
            localStorage.setItem("access_token", data.access);
            localStorage.setItem("refresh_token", data.refresh);
            btn.textContent = 'Signing in...';

            const roleRoutes = {
                admin: '/dashboard/',
                manager: '/manager/',
                officer: '/officer/',
                cashier: '/cashier/',
                customer: '/customer/'
            };

            const profile = await fetch("/api/auth/profile/", {
            method: "GET",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${data.access}`
            }
            });
            if (!profile) {
                return;
            }
            const user = await profile.json();
            const route = roleRoutes[user.role] || '/forbidden/';
            window.location.href = route;

        } else {
            if (response.status === 403 || data.error === 'forbidden') {
                document.getElementById("output").textContent = "Access denied. Please contact support.";
                btn.disabled = true;
            } else {
                document.getElementById("output").textContent = data.error === 'account_locked' ? "Account is locked. Please contact support." : "Login failed. Please check your credentials.";
                btn.disabled = data.error === 'account_locked';
            }
        }

    } catch (error) {
        document.getElementById("output").textContent = error;
    }

});

function togglePw() {
    const p = document.getElementById('password');
    p.type = p.type === 'password' ? 'text' : 'password';
}
