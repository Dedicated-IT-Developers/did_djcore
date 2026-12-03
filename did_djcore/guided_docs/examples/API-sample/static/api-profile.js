
document.addEventListener("DOMContentLoaded", async () => {
  const response = await apiRequest("/api/profile/");
  if (!response || !response.ok) return;
  const profile = await response.json();
  document.getElementById("profileFirstName").value = profile.first_name || "";
  document.getElementById("profileLastName").value = profile.last_name || "";
  document.getElementById("profileEmailInput").value = profile.email || "";
  
});

document.addEventListener("click", async (event) => {
  if (event.target.id !== "saveProfileBtn") return;
  const response = await apiRequest("/api/profile/", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ first_name: document.getElementById("profileFirstName").value.trim(),
                           last_name: document.getElementById("profileLastName").value.trim(),
                           email: document.getElementById("profileEmailInput").value }),
  });
  toast(response && response.ok ? "Profile updated." : "Profile could not be updated.", response && response.ok ? "success" : "error");
});
