const tokenKey = "taskflow_token";

export const session = {
  read: () => sessionStorage.getItem(tokenKey),
  save: (token) => sessionStorage.setItem(tokenKey, token),
  clear: () => sessionStorage.removeItem(tokenKey),
};

export async function api(path, { method = "GET", data, authenticated = true, signal } = {}) {
  const headers = { Accept: "application/json" };
  const token = session.read();
  if (authenticated && token) headers.Authorization = "Bearer " + token;
  if (data !== undefined) headers["Content-Type"] = "application/json";
  let response;
  try {
    response = await fetch("/api" + path, { method, headers, body: JSON.stringify(data), signal });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new Error("Сервер недоступен. Проверьте соединение и повторите попытку.");
  }
  if (response.status === 401 && authenticated && token === session.read()) {
    session.clear();
    location.replace("/login?expired=1");
  }
  if (response.status === 204) return;
  const result = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = result?.detail;
    const message = Array.isArray(detail) ? detail.map((item) => item.msg).join(" ") : detail;
    throw new Error(message || "Сервер не смог обработать запрос.");
  }
  return result;
}

export function icon(name) {
  const namespace = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(namespace, "svg");
  const use = document.createElementNS(namespace, "use");
  svg.setAttribute("class", "icon");
  svg.setAttribute("aria-hidden", "true");
  use.setAttribute("href", "/static/assets/icons.svg#" + name);
  svg.append(use);
  return svg;
}

export function el(tag, className = "", ...children) {
  const node = document.createElement(tag);
  node.className = className;
  node.append(...children);
  return node;
}

export function showFormError(form, message = "") {
  const notice = form.querySelector(".form-error");
  notice.textContent = message;
  notice.hidden = !message;
}
