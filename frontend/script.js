console.log("script.js started");

const deviceName = document.getElementById("device-name");
const deviceType = document.getElementById("device-type");

const deviceBrightness = document.getElementById("device-brightness");
const deviceTemperature = document.getElementById("device-temperature");

const usernameInput = document.getElementById("username");
const passwordInput = document.getElementById("password"); 
const registerBtn = document.getElementById("registerBtn");
const registerMessage = document.getElementById("registerMessage");

const loginUsername = document.getElementById("loginUsername")
const loginPassword = document.getElementById("loginPassword")
const loginBtn = document.getElementById("loginBtn")
const loginMessage = document.getElementById("loginMessage")

const authStatus = document.getElementById("authStatus");
const usernameStatus = document.getElementById("usernameStatus");
const logoutBtn = document.getElementById("logoutBtn");


registerBtn.addEventListener("click", function() {
    const username = usernameInput.value;
    const password = passwordInput.value;

    fetch("/register", {
        method: "POST",
        headers: {
            "Content-Type": "application/json" 
        },
        body: JSON.stringify({
            username: username,
            password: password
        })
    })
    .then(function(response) {
        return response.json().then(function(data) {
            return {
                ok: response.ok,
                data: data
            };
        });
    })
    .then(function(result) {
        if (result.ok) {
            registerMessage.textContent = result.data.message;
            registerMessage.className = "register-success";
            usernameInput.value = "";
            passwordInput.value = "";
        } else {
            registerMessage.textContent = result.data.detail;
            registerMessage.className = "register-error"
        }
    });
});

loginBtn.addEventListener("click", function() {
    const username = loginUsername.value;
    const password = loginPassword.value;

    loginUsername.value = "";
    loginPassword.value = "";

    fetch("/login", {
        method: "POST",
        headers: {
            "Content-type": "application/json"
        },
        body: JSON.stringify({
            username: username,
            password: password
        })
    })
    .then(function(response) {
        return response.json();
    })
    .then(function(data) {
        localStorage.setItem("token", data.access_token);
        authStatus.textContent = "You are logged in!";
        authStatus.className = "register-success";
        loadDevices();
    
        fetch("/me", {
            headers: {
                "Authorization": "Bearer " + localStorage.getItem("token")
            }
        })
        .then(function(response) {
            if (response.status === 401) {
            localStorage.removeItem("token");
            authStatus.textContent = "Your session has expired. Please log in again!";
            authStatus.className = "register-error";
            usernameStatus.textContent = "";
            lights.textContent = "";
            thermostats.textContent = "";
            locks.textContent = "";
            return null;
        }
            return response.json();
        })
        .then(function(data) {
            usernameStatus.textContent = "👤 " + data.username;
        });
    });
});
const brightnessField = document.getElementById("brightness-field");
const temperatureField = document.getElementById("temperature-field");
deviceType.addEventListener("change", function() {
    if (deviceType.value === "light") {
        brightnessField.style.display = "block";
        temperatureField.style.display = "none";
    }
    if (deviceType.value === "thermostat") {
        brightnessField.style.display = "none";
        temperatureField.style.display = "block";
    }
    if (deviceType.value === "door_lock") {
        brightnessField.style.display = "none";
        temperatureField.style.display = "none";
    }
});
brightnessField.style.display = "block";
temperatureField.style.display = "none";

const addDeviceButton = document.getElementById("add-device-button")

const lights = document.getElementById("lights");
const thermostats = document.getElementById("thermostats");
const locks = document.getElementById("locks");

addDeviceButton.addEventListener("click", function() {
    const name = deviceName.value;
    const type = deviceType.value;

    if (name.trim() === "") {
        alert("Enter a device name");
        return;
    }

    if (type === "light" && deviceBrightness.value === "") {
        alert("Enter brightness");
        return;
    }
    if (type === "thermostat" && deviceTemperature.value === "") {
        alert("Enter temperature");
        return;
    }

    let brightness = null;
    let temperature = null;
    let is_locked = null;

    if (type === "light") {
        brightness = deviceBrightness.value;
    }
    if (type === "thermostat") {
        temperature = deviceTemperature.value;
    }
    if (type === "door_lock") {
        is_locked = false;
    }

    fetch("/devices", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "Authorization": "Bearer " + localStorage.getItem("token")
        },
        body: JSON.stringify({
            name: name,
            device_type: type,
            brightness: brightness,
            temperature: temperature,
            is_locked: is_locked
        })
    })
    .then(response => {
        if (!response.ok) {
            return response.json().then(error => {
                alert(error.detail[0].msg);
                return null;
            });
        }

        return response.json();
    })

    .then(data => {
        if (data === null) {
            return;
        }

    loadDevices();

    deviceName.value = "";
    deviceBrightness.value = "";
    deviceTemperature.value = "";
});
});

function getPowerStatus(isOn) {
    if (isOn) {
        return "● On";
    } else {
        return "● Off";
    }
}

function getBrightnessText(brightness) {
    return "Bright: " + brightness + "%"
}

function getTemperatureText(temperature) {
    return "Temp: " + temperature + "°C"
}

function getLockStatus(isLocked) {
    if (isLocked) {
        return "🔒 Locked";
    } else {
        return "🔓 Unlocked";
    }
}

function loadDevices() {
    lights.textContent = "";
    thermostats.textContent = "";
    locks.textContent = "";

    fetch("/devices", {
        headers: {
            "Authorization": "Bearer " + localStorage.getItem("token")
        }
    })
        .then(response => {
            if (response.status === 401) {
                localStorage.removeItem("token");
                authStatus.textContent = "Your session has expired. Please log in again.";
                authStatus.className = "register-error";
                usernameStatus.textContent = "";
                return null;
            }
            if (!response.ok) {
                throw new Error("Failed to load devices");
            }    
            return response.json();
        })
        .then(data => {
            if (data === null) {
                return;
            }    
            for (let i = 0; i < data.length; i++) {
                    const card = document.createElement("div");

                    if (data[i].device_type === "light") {
                        card.classList.add("card-light");
                    }
                    if (data[i].device_type === "thermostat") {
                        card.classList.add("card-thermostat");
                    }
                    if (data[i].device_type === "door_lock") {
                        card.classList.add("card-door");
                    }

                    const button = document.createElement("button");
                    const deleteButton = document.createElement("button");
                    deleteButton.textContent = "Delete"
                    deleteButton.addEventListener("click", function() {
                        if (!confirm("Delete this device?")) {
                            return;
                        }
                        fetch("/devices/" + data[i].id, {
                            method: "DELETE",
                            headers: {
                                "Authorization": "Bearer " + localStorage.getItem("token")
                            }
                        })
                        .then(response => {
                            return response.json();
                        })
                        .then(deletedDevice => {
                            loadDevices();
                        });
                    });

                    button.addEventListener("click", function() {
                        if (data[i].is_on) {
                            fetch("/devices/" + data[i].id + "/off", {
                                method: "PUT", 
                                headers: {
                                    "Authorization": "Bearer " + localStorage.getItem("token")
                                }
                            })
                            .then(response => {
                                return response.json();
                            })
                            .then(updatedDevice => {
                                data[i].is_on = updatedDevice.is_on;
                                is_on.textContent = getPowerStatus(updatedDevice.is_on);  
                                
                                is_on.classList.remove("device-on", "device-off");
                                if (updatedDevice.is_on) {
                                    is_on.classList.add("device-on");
                                }  else {
                                    is_on.classList.add("device-off");
                                }

                                button.classList.remove("button-on", "button-off");

                                if (updatedDevice.is_on) {
                                    button.classList.add("button-on");
                                } else {
                                    button.classList.add("button-off");
                                }

                                if (updatedDevice.is_on) {
                                    button.textContent = "Turn Off";
                                } else {
                                    button.textContent = "Turn On"
                                }
                            })
                        } else {
                            fetch("/devices/" + data[i].id + "/on", {
                                method: "PUT",
                                headers: {
                                    "Authorization": "Bearer " + localStorage.getItem("token")
                                }
                                })
                                .then(response => {
                                    return response.json();
                            })
                            .then(updatedDevice => {
                                data[i].is_on = updatedDevice.is_on;
                                is_on.textContent = 'is_on: ' + updatedDevice.is_on;
                                is_on.textContent = getPowerStatus(updatedDevice.is_on);

                                button.classList.remove("button-on", "button-off");

                                if (updatedDevice.is_on) {
                                    button.classList.add("button-on");
                                } else {
                                    button.classList.add("button-off");
                                }

                                if (updatedDevice.is_on) {
                                    is_on.classList.add("device-on");
                                } else {
                                    is_on.classList.add("device-off");
                                }

                                if (updatedDevice.is_on) {
                                    button.textContent = "Turn Off";
                                } else {
                                    button.textContent = "Turn On"
                                }
                            });
                        }
                    });
                    const title = document.createElement("h3");
                    const type = document.createElement("p");
                    const id = document.createElement("p");
                    const is_on = document.createElement("p");
                    
                    title.textContent = data[i].name;
                    type.textContent = data[i].device_type;
                    id.textContent = 'ID: ' + data[i].id;
                    is_on.textContent = getPowerStatus(data[i].is_on);
                    if (data[i].is_on) {
                        button.textContent = "Turn Off";
                    } else {
                        button.textContent = "Turn On";
                    }
                    if (data[i].is_on) {
                        is_on.classList.add("device-on");
                    } else {
                        is_on.classList.add("device-off");
                    }
                    if (data[i].is_on) {
                        button.classList.add("button-on");
                    } else {
                        button.classList.add("button-off");
                    }

                    card.appendChild(title);
                    card.appendChild(type);
                    card.appendChild(id);
                    card.appendChild(is_on);
                    card.appendChild(button);
                    card.appendChild(deleteButton);
                    if (data[i].device_type === 'light') {
                        const brightnessControl = document.createElement("div");
                        brightnessControl.classList.add("device-control");
                        const brightness = document.createElement("p");
                        const brightnessRow = document.createElement("div");
                        brightnessRow.classList.add("device-control-row");
                        const brightnessInput = document.createElement("input");
                        brightnessInput.type = "number";
                        brightnessInput.min = 0;
                        brightnessInput.max = 100;
                        brightnessInput.value = data[i].brightness;
                        brightnessRow.appendChild(brightnessInput);
                        const brightnessButton = document.createElement("button");
                        brightnessButton.textContent = "Apply";
                        brightnessButton.addEventListener("click", function() {
                            fetch("/devices/" + data[i].id + "/brightness", {
                                method: "PUT",
                                headers: {
                                    "Content-Type": "application/json",
                                    "Authorization": "Bearer " + localStorage.getItem("token")
                                },
                                body: JSON.stringify({
                                    brightness: brightnessInput.value
                                })
                            })
                            .then(response => {
                                return response.json();
                            })
                            .then(updatedDevice => {
                                data[i].brightness = updatedDevice.brightness;
                                brightness.textContent = getBrightnessText(updatedDevice.brightness);
                            })
                        });
                        brightness.textContent = getBrightnessText(data[i].brightness);
                        brightnessControl.appendChild(brightness);
                        brightnessRow.appendChild(brightnessButton);
                        brightnessControl.appendChild(brightnessRow);
                        card.appendChild(brightnessControl);
                    }
                    if (data[i].device_type === 'thermostat') {
                        const temperatureControl = document.createElement("div");
                        temperatureControl.classList.add("device-control");
                        const temperature = document.createElement("p");
                        const temperatureRow = document.createElement("div");
                        temperatureRow.classList.add("device-control-row");
                        const temperatureInput = document.createElement("input")
                        temperatureInput.type = "number"
                        temperatureInput.min = 10;
                        temperatureInput.max = 30;
                        temperatureInput.value = data[i].temperature;
                        temperatureRow.appendChild(temperatureInput);
                        const temperatureButton = document.createElement("button");
                        temperatureButton.textContent = "Apply";
                        temperatureButton.addEventListener("click", function() {
                            fetch("/devices/" + data[i].id + "/temperature", {
                                method: "PUT",
                                headers: {
                                    "Content-type": "application/json",
                                    "Authorization": "Bearer " + localStorage.getItem("token")
                                },
                                body: JSON.stringify({
                                    temperature: temperatureInput.value
                                })
                            })
                            .then(response => {
                                return response.json();
                            })
                            .then(updatedDevice => {
                                data[i].temperature = updatedDevice.temperature;
                                temperature.textContent = getTemperatureText(updatedDevice.temperature);
                            })
                        });
                        temperature.textContent = getTemperatureText(data[i].temperature);
                        temperatureControl.appendChild(temperature);
                        temperatureRow.appendChild(temperatureButton);
                        temperatureControl.appendChild(temperatureRow);
                        card.appendChild(temperatureControl);
                    }
                    if (data[i].device_type === 'door_lock') {
                        const is_locked = document.createElement("p");
                        is_locked.textContent = getLockStatus(data[i].is_locked);
                        if (data[i].is_locked) {
                            is_locked.classList.add("device-locked");
                        } else {
                            is_locked.classList.add("device-unlocked");
                        }
                        card.appendChild(is_locked);
                        const door_lockButton = document.createElement("button")
                        door_lockButton.textContent = "Toggle Lock"
                        card.appendChild(door_lockButton)
                        door_lockButton.addEventListener("click", function() {
                            if (data[i].is_locked) {
                                fetch("/devices/" + data[i].id + "/unlock", {
                                    method: "PUT", 
                                    headers: {
                                        "Authorization": "Bearer " + localStorage.getItem("token")
                                    }
                                })
                                .then(response => {
                                    return response.json();
                                })
                                .then(updatedDevice => {
                                    data[i].is_locked = updatedDevice.is_locked;
                                    is_locked.textContent = getLockStatus(updatedDevice.is_locked);
                                    is_locked.classList.remove("device-locked");
                                    is_locked.classList.add("device-unlocked");
                                })
                            } else {
                                fetch("/devices/" + data[i].id + "/lock", {
                                    method: "PUT",
                                    headers: {
                                        "Authorization": "Bearer " + localStorage.getItem("token")
                                    }
                                })
                                .then(response => {
                                    return response.json()
                                })
                                .then(updatedDevice => {
                                    data[i].is_locked = updatedDevice.is_locked;
                                    is_locked.textContent = getLockStatus(updatedDevice.is_locked);
                                    is_locked.classList.remove("device-unlocked");
                                    is_locked.classList.add("device-locked");
                                })
                            }
                        })
                    }
                    if (data[i].device_type === "light") {
                        lights.appendChild(card);
                    }
                    if (data[i].device_type === "thermostat") {
                        thermostats.appendChild(card);
                    }
                    if (data[i].device_type === "door_lock") {
                        locks.appendChild(card);
                    }
                };
        });
}

if (localStorage.getItem("token")) {
    authStatus.textContent = "You are logged in!";
    authStatus.className = "register-success";
    loadDevices();

    loginUsername.value = "";
    loginPassword.value = "";

    fetch("/me", {
        headers: {
            "Authorization": "Bearer " + localStorage.getItem("token")
        }
    })
    .then(function(response) {
        if (response.status === 401) {
            localStorage.removeItem("token");
            authStatus.textContent = "Your session has expired. Please log in again.";
            authStatus.className = "register-error";
            usernameStatus.textContent = "";
            lights.textContent = "";
            thermostats.textContent = "";
            locks.textContent = "";
            return null;
        }
        return response.json();
    })
    .then(function(data) {
        usernameStatus.textContent = "👤 " + data.username;
    });
}

const categoryButtons = document.querySelectorAll(".category-button");

categoryButtons.forEach(function(button) {
    button.addEventListener("click", function() {
        const category = button.parentElement;
        const content = category.querySelector("div");
        const arrow = button.querySelector("span");

        if (window.innerWidth <= 600) {
    if (content.classList.contains("mobile-closed")) {
        content.classList.remove("mobile-closed");
        arrow.textContent = "▼";
    } else {
        content.classList.add("mobile-closed");
        arrow.textContent = "▲";
    }
} else if (content.style.maxHeight === "0px") {
    content.style.maxHeight = content.scrollHeight + "px";
    arrow.textContent = "▼";
} else {
    content.style.maxHeight = "0px";
    arrow.textContent = "▲";
}
    });
});

logoutBtn.addEventListener("click", function() {
    localStorage.removeItem("token");

    authStatus.textContent = "You have been logged out.";
    authStatus.className = "register-error";

    lights.textContent = "";
    thermostats.textContent = "";
    locks.textContent = "";
})

setInterval(function() {
    if (!localStorage.getItem("token")) {
        return;
    }

    fetch("/me", {
        headers: {
            "Authorization": "Bearer " + localStorage.getItem("token")
        }
    })
    .then(function(response) {
        if (response.status === 401) {
            localStorage.removeItem("token");
            authStatus.textContent = "Your session has expired. Please log in again.";
            authStatus.className = "register-error";
            usernameStatus.textContent = "";
            lights.textContent = "";
            thermostats.textContent = "";
            locks.textContent = "";
        }
    });
}, 5000);