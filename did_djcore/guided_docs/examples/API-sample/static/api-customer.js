const API = {
    LIST: "/api/customer/",
}

document.addEventListener("DOMContentLoaded", () => {
    loadCustomers();
});

async function loadCustomers() {
    const response = await apiRequest(
        API.LIST
    );
    if (!response || !response.ok) {
        console.log("Unable to load courses.","error");
        return;
    }
    const result = await response.json();
    console.log(result);
    document.getElementById('result').textContent = result.result;
}
