document.getElementById("registerForm").addEventListener("submit", async function(e) {
    e.preventDefault();
    const btn =document.getElementById("registerBtn");
    const output =document.getElementById("output");
    const first_name =document.getElementById("first_name").value.trim();
    const last_name =document.getElementById("last_name").value.trim();
    const email =document.getElementById("email").value.trim();
    const password =document.getElementById("password").value;
    const password2 =document.getElementById("password2").value;

    if (password !== password2) {
        output.textContent ="Passwords do not match.";
        return;
    }
    btn.disabled = true;
    btn.textContent ="Creating account...";

    try {
        const response =
            await fetch(
                "/api/auth/register/",
                {
                    method: "POST",
                    headers: {
                        "Content-Type":"application/json"
                    },
                    body: JSON.stringify({
                        first_name,
                        last_name,
                        email,
                        password
                    })
                }
            );
        const data =await response.json();
        if (response.ok) {
            output.textContent =data.message ||"Registration successful. Please check your email.";
            output.classList.add("is-success");
            btn.textContent ="Registration successful";
            return;
        }
        if (data.details) {
            let messages = [];
            Object.values(data.details)
                .forEach(errors => {
                    messages.push(
                        ...errors
                    );
                });
            output.textContent =messages.join(" ");
        }
        else {
            output.textContent =data.detail ||data.error ||"Registration failed.";
        }
        btn.disabled = false;
        btn.textContent ="Create account";
    }
    catch (error) {
        console.error(error);
        output.textContent ="Unable to connect to the server.";
        btn.disabled = false;
        btn.textContent ="Create account";
    }
});
