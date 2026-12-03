function getAccessToken() {return localStorage.getItem("access_token");}
function getRefreshToken() {return localStorage.getItem("refresh_token");}
function forceLogout() {localStorage.clear();window.location.href = "/login/";}
async function logout() {
    try {
        const access = getAccessToken();
        const refresh = getRefreshToken();
        if (access && refresh) {
            await fetch("/api/auth/logout/",
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        "Authorization": `Bearer ${access}`
                    },body: JSON.stringify({refresh: refresh})
                }
            );
        }
    }
    catch (error) {console.error("Logout request failed.");}
    finally {forceLogout();}
}
async function refreshAccessToken() {
    const refresh =getRefreshToken();
    if (!refresh) {await logout();return false;}
    try {
        const response = await fetch("/api/auth/refresh/",
            {
                method: "POST",
                headers: {
                    "Content-Type":
                    "application/json"
                },
                body: JSON.stringify({refresh})
            }
        );
        if (!response.ok) {await logout();return false;}
        const data =await response.json();
        localStorage.setItem("access_token",data.access);
        if (data.refresh) {
            localStorage.setItem("refresh_token",data.refresh);
        }
        return true;
    } catch {
        await logout();
        return false;
    }
}
async function apiRequest(url,options = {}) {
    let access =getAccessToken();
    options.headers = {
        ...(options.headers || {}),
        Authorization:`Bearer ${access}`
    };
    let response =await fetch(url,options);
    if (response.status === 401) {
        const refreshed =await refreshAccessToken();
        if (!refreshed) {return null;}
        access =getAccessToken();
        options.headers = {
            ...(options.headers || {}),
            Authorization:`Bearer ${access}`
        };
        response =await fetch(url,options);
    }
    return response;
}
async function apiDownload(url, filename) {
    const response = await apiRequest(url);
    if (!response.ok) {throw new Error("Download failed.");}
    const blob = await response.blob();
    const objectUrl = window.URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = objectUrl;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(objectUrl);
};
//Logout button event
document.getElementById("logoutBtn").addEventListener("click", async function() {
    if (!confirm("Are you sure you want to logout?")) {return;}
    await logout();
});