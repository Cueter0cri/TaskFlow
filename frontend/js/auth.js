import { api, session, showFormError } from "./api.js";

const form = document.querySelector("#auth-form");
const register = document.body.dataset.mode === "register";
const params = new URLSearchParams(location.search);
if (session.read()) location.replace("/");
if (params.has("expired")) showFormError(form, "Сессия истекла. Войдите снова.");

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const submit = form.querySelector("button");
  const label = submit.textContent.trim();
  submit.disabled = true;
  submit.textContent = "Подождите…";
  showFormError(form);
  const credentials = Object.fromEntries(new FormData(form));
  credentials.email = credentials.email.trim();
  try {
    if (register) {
      credentials.name = credentials.name.trim();
      await api("/auth/register", { method: "POST", data: credentials, authenticated: false });
      delete credentials.name;
    }
    const token = await api("/auth/login", { method: "POST", data: credentials, authenticated: false });
    session.save(token.access_token);
    location.replace("/");
  } catch (error) {
    showFormError(form, error.message);
  } finally {
    submit.disabled = false;
    submit.textContent = label;
  }
});
