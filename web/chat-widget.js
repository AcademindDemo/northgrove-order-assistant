const form = document.getElementById("chat-form");
const input = document.getElementById("message");
const messages = document.getElementById("messages");

function show(role, text) {
  const item = document.createElement("li");
  item.className = role;
  item.textContent = text;
  messages.append(item);
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message) return;
  show("customer", message);
  input.value = "";
  const response = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message }),
  });
  const { reply } = await response.json();
  show("assistant", reply);
});
