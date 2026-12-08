document.addEventListener("DOMContentLoaded", () => {
    // Auto-dismiss flash alerts after 5 seconds
    document.querySelectorAll(".flash").forEach((el) => {
        setTimeout(() => {
            el.style.transition = "opacity 0.4s ease";
            el.style.opacity = "0";
            setTimeout(() => el.remove(), 400);
        }, 5000);
    });
});

function fillDemo(email, password) {
    const emailInput = document.getElementById("email");
    const passInput = document.getElementById("password");
    if (emailInput && passInput) {
        emailInput.value = email;
        passInput.value = password;
    }
}
