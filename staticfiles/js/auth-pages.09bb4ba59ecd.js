/* Small, accessible interactions shared by login and registration pages. */
(function () {
    "use strict";

    document.querySelectorAll("[data-toggle-password]").forEach(function (button) {
        button.addEventListener("click", function () {
            var field = document.getElementById(button.getAttribute("data-toggle-password"));
            if (!field) return;
            var reveal = field.type === "password";
            field.type = reveal ? "text" : "password";
            button.textContent = reveal ? "Hide" : "Show";
            button.setAttribute("aria-label", (reveal ? "Hide" : "Show") + " password");
            field.focus();
        });
    });

    var loginPassword = document.getElementById("loginPassword");
    var capsWarning = document.getElementById("loginCapsWarning");
    if (loginPassword && capsWarning) {
        ["keyup", "keydown"].forEach(function (eventName) {
            loginPassword.addEventListener(eventName, function (event) {
                capsWarning.hidden = !event.getModifierState || !event.getModifierState("CapsLock");
            });
        });
    }

    var registerForm = document.getElementById("registerForm");
    if (registerForm) {
        var password1 = document.getElementById("id_password1");
        var password2 = document.getElementById("id_password2");
        var strengthBar = document.getElementById("passwordStrengthBar");
        var strengthText = document.getElementById("passwordStrengthText");
        var matchMessage = document.getElementById("passwordMatchMessage");
        var email = document.getElementById("registerEmail");

        if (password1 && strengthBar && strengthText) {
            password1.addEventListener("input", function () {
                var value = password1.value;
                var score = 0;
                if (value.length >= 8) score++;
                if (/[A-Z]/.test(value) && /[a-z]/.test(value)) score++;
                if (/\d/.test(value)) score++;
                if (/[^A-Za-z0-9]/.test(value)) score++;
                var labels = ["Password strength", "Weak", "Fair", "Good", "Strong"];
                var colors = ["#d7dce5", "#dc5555", "#e69a35", "#65a66b", "#23865c"];
                strengthBar.style.width = (score * 25) + "%";
                strengthBar.style.background = colors[score];
                strengthText.textContent = labels[score];
                if (password2 && password2.value) updatePasswordMatch();
            });
        }

        function updatePasswordMatch() {
            if (!password1 || !password2 || !matchMessage) return true;
            if (!password2.value) {
                matchMessage.textContent = "";
                return true;
            }
            var matches = password1.value === password2.value;
            matchMessage.textContent = matches ? "Passwords match." : "Passwords do not match yet.";
            matchMessage.style.color = matches ? "#23865c" : "#c73535";
            return matches;
        }
        if (password2) password2.addEventListener("input", updatePasswordMatch);

        registerForm.addEventListener("submit", function (event) {
            var valid = true;
            if (email && !email.checkValidity()) {
                var emailError = document.querySelector('[data-error-for="registerEmail"]');
                if (emailError) emailError.textContent = "Please enter a valid email address.";
                valid = false;
            }
            if (password1 && password2 && password2.value && password1.value !== password2.value) {
                updatePasswordMatch();
                valid = false;
            }
            if (!valid) {
                event.preventDefault();
                return;
            }
            var submit = registerForm.querySelector(".auth-submit");
            if (submit) {
                submit.disabled = true;
                submit.querySelector("span").textContent = "Creating account...";
            }
        });
    }

    var loginForm = document.getElementById("loginForm");
    if (loginForm) {
        loginForm.addEventListener("submit", function (event) {
            var username = document.getElementById("loginUsername");
            var password = document.getElementById("loginPassword");
            var valid = true;
            [[username, "Please enter your username."], [password, "Please enter your password."]].forEach(function (item) {
                var field = item[0];
                if (!field) return;
                var error = document.querySelector('[data-error-for="' + field.id + '"]');
                if (!field.value.trim()) {
                    if (error) error.textContent = item[1];
                    valid = false;
                } else if (error) error.textContent = "";
            });
            if (!valid) {
                event.preventDefault();
                return;
            }
            var submit = loginForm.querySelector(".auth-submit");
            if (submit) {
                submit.disabled = true;
                submit.querySelector("span").textContent = "Signing in...";
            }
        });
    }
})();
