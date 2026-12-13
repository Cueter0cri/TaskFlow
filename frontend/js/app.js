import { api, el, icon, session, showFormError } from "./api.js";

const $ = (selector) => document.querySelector(selector);
const view = $("#view");
const dialog = $("#dialog");
const dialogBody = $("#dialog-body");
const pageAction = $("#page-action");
const statusLabels = { todo: "К выполнению", in_progress: "В процессе", completed: "Выполнено" };
const priorityLabels = { low: "Низкий", medium: "Средний", high: "Высокий" };
const statusColors = { todo: "slate", in_progress: "violet", completed: "green" };
const priorityColors = { low: "slate", medium: "amber", high: "red" };
const pages = {
  overview: ["Обзор", "Статистика задач и ближайшие сроки", "Новая задача"],
  tasks: ["Мои задачи", "Поиск, фильтрация и управление задачами", "Новая задача"],
  categories: ["Категории", "Группируйте задачи по темам и проектам", "Новая категория"],
  profile: ["Личный кабинет", "Данные аккаунта и настройки пароля", ""],
};
const dateFormat = new Intl.DateTimeFormat("ru", { day: "numeric", month: "short" });
const fullDate = new Intl.DateTimeFormat("ru", { day: "numeric", month: "long", year: "numeric" });
const headerDate = new Intl.DateTimeFormat("ru", { weekday: "long", day: "numeric", month: "long" });
const filters = { search: "", status: "", priority: "", category_id: "", sort: "created_desc" };
let user;
let categories = [];
let route;
let pageRequest;
let listRequest;
let searchTimer;
let toastTimer;
let dialogVersion = 0;
let editReturn;
let dialogBusy = false;

function dateKey(value = new Date()) {
  const part = (number) => String(number).padStart(2, "0");
  return [value.getFullYear(), part(value.getMonth() + 1), part(value.getDate())].join("-");
}

function button(label, action, { type = "", name, title } = {}) {
  const node = el("button", title ? "icon-button" : "button " + type);
  node.type = "button";
  if (name) node.append(icon(name));
  if (label) node.append(label);
  if (title) {
    node.title = title;
    node.setAttribute("aria-label", title);
  }
  if (action) node.addEventListener("click", action);
  return node;
}

function state(message, { name, action, label = "Повторить" } = {}) {
  const box = el("div", "state");
  if (name) box.append(icon(name));
  box.append(el("p", "", message));
  if (action) box.append(button(label, action));
  return box;
}

function loading() {
  const node = state("Загрузка…");
  node.setAttribute("role", "status");
  return node;
}

function toast(message) {
  const box = $("#toast");
  box.replaceChildren(icon("check"), message);
  box.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { box.hidden = true; }, 3500);
}

function updateAccount() {
  $("#account-name").textContent = user.name;
  $("#account-email").textContent = user.email;
  $("#account-avatar").textContent = user.name.split(/\s+/).slice(0, 2)
    .map((word) => Array.from(word)[0]).join("").toUpperCase();
}

function selectedRoute() {
  const selected = location.hash.slice(1);
  return Object.hasOwn(pages, selected) ? selected : "overview";
}

async function navigate() {
  pageRequest?.abort();
  listRequest?.abort();
  clearTimeout(searchTimer);
  pageRequest = new AbortController();
  const { signal } = pageRequest;
  route = selectedRoute();
  const screen = route;
  const [title, description, action] = pages[screen];
  $("#crumb").textContent = title;
  $("#page-title").textContent = title;
  $("#page-description").textContent = description;
  document.title = title + " · TaskFlow";
  pageAction.hidden = !action;
  pageAction.disabled = true;
  pageAction.querySelector("span").textContent = action;
  for (const link of document.querySelectorAll(".navigation a")) {
    if (link.hash === "#" + screen) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  $("#main").setAttribute("aria-busy", "true");
  view.replaceChildren(el("section", "panel", loading()));
  try {
    if (screen === "profile") {
      user = await api("/users/me", { signal });
      if (signal.aborted) return;
      updateAccount();
      renderProfile();
    } else {
      const [available, stats] = await Promise.all([
        api("/categories", { signal }),
        screen === "overview" ? api("/stats?today=" + dateKey(), { signal }) : null,
      ]);
      if (signal.aborted) return;
      categories = available;
      if (screen === "overview") renderOverview(stats);
      if (screen === "tasks") renderTasks();
      if (screen === "categories") renderCategories();
    }
    pageAction.disabled = false;
  } catch (error) {
    if (!signal.aborted) view.replaceChildren(el("section", "panel", state(error.message, {
      name: "alert", action: navigate,
    })));
  } finally {
    if (!signal.aborted) $("#main").setAttribute("aria-busy", "false");
  }
}

function panelHeading(title, caption, action) {
  const heading = el("div", "panel-heading", el("div", "", el("h2", "", title), el("p", "muted", caption)));
  if (action) heading.append(action);
  return heading;
}

function deadline(task) {
  if (!task.deadline) return el("span", "muted", "Без срока");
  const overdue = task.status !== "completed" && task.deadline < dateKey();
  const time = el("time", overdue ? "due overdue" : "due", icon("calendar"));
  time.dateTime = task.deadline;
  time.append(task.deadline === dateKey() ? "Сегодня" : dateFormat.format(new Date(task.deadline + "T12:00:00")));
  if (overdue) time.title = "Срок истёк";
  return time;
}

function dot(color) {
  const node = el("span", "dot");
  node.style.backgroundColor = color;
  return node;
}

function categoryLabel(category) {
  return category
    ? el("span", "category-label", dot(category.color), category.name)
    : el("span", "muted", "Без категории");
}

function renderOverview(stats) {
  const metrics = [
    ["tasks", "violet", "Всего задач", stats.total],
    ["check", "green", "Выполнено", stats.completed],
    ["progress", "amber", "В процессе", stats.in_progress],
    ["alert", "red", "Просрочено", stats.overdue],
  ];
  const cards = el("div", "metric-grid", ...metrics.map(([name, color, label, value]) =>
    el("article", "panel metric",
      el("span", "metric-icon " + color, icon(name)),
      el("strong", "metric-number", String(value)),
      el("p", "metric-label", label),
    )));
  const allTasks = el("a", "button subtle", "Все задачи", icon("arrow"));
  allTasks.href = "#tasks";
  const upcoming = el("section", "panel", panelHeading("Ближайшие задачи", "Сроки открытых задач", allTasks));
  const rows = el("div", "upcoming-list");
  for (const task of stats.upcoming) {
    const row = el("button", "upcoming-row",
      el("span", "row-icon violet", icon("tasks")),
      el("span", "", el("strong", "", task.title), el("small", "", categoryLabel(findCategory(task)))),
      deadline(task),
    );
    row.type = "button";
    row.addEventListener("click", () => openTask(task.id));
    rows.append(row);
  }
  if (!stats.upcoming.length) rows.append(state("Задач с ближайшими сроками пока нет.", { name: "calendar" }));
  upcoming.append(rows);

  const percent = stats.completion_percent;
  const ring = el("div", "ring", el("div", "ring-center", el("strong", "", percent + "%"), el("span", "", "выполнено")));
  if (stats.total) {
    ring.style.setProperty("--progress", 100 * stats.completed / stats.total + "%");
    ring.style.setProperty("--active", 100 * (stats.completed + stats.in_progress) / stats.total + "%");
    ring.style.setProperty("--remaining", "#c5c2d5");
  }
  const legend = el("ul", "legend");
  for (const [label, value, color] of [
    ["Выполнено", stats.completed, "#6957d5"],
    ["В процессе", stats.in_progress, "#d29432"],
    ["К выполнению", stats.todo, "#c5c2d5"],
  ]) legend.append(el("li", "", dot(color), label, el("strong", "", String(value))));
  const progress = el("section", "panel",
    panelHeading("Прогресс", "Распределение задач по статусу"), el("div", "chart", ring), legend,
  );
  view.replaceChildren(cards, el("div", "dashboard-grid", upcoming, progress));
}

function findCategory(task) {
  return categories.find((category) => category.id === task.category_id);
}

function selectField(name, choices, value) {
  const input = el("select");
  input.name = name;
  for (const [key, label] of choices) input.add(new Option(label, key));
  input.value = value;
  return input;
}

function inputField(name, type, value = "", attributes = {}) {
  const input = el("input");
  Object.assign(input, { name, type, value, ...attributes });
  return input;
}

function field(title, control, className = "") {
  return el("label", className, title, control);
}

function categoryChoices(emptyLabel) {
  return [["", emptyLabel], ...categories.map(({ id, name }) => [String(id), name])];
}

function renderTasks() {
  if (!categories.some(({ id }) => String(id) === filters.category_id)) filters.category_id = "";
  const form = el("form", "panel filter-bar");
  const search = inputField("search", "search", filters.search, { placeholder: "Название или описание", maxLength: 160 });
  const searchField = field("Поиск", search, "search-field");
  searchField.append(icon("search"));
  const selects = [
    ["Статус", "status", [["", "Все статусы"], ...Object.entries(statusLabels)]],
    ["Приоритет", "priority", [["", "Все приоритеты"], ...Object.entries(priorityLabels)]],
    ["Категория", "category_id", categoryChoices("Все категории")],
    ["Сортировка", "sort", [
      ["created_desc", "Сначала новые"], ["created_asc", "Сначала старые"],
      ["deadline_asc", "Ближайший срок"], ["deadline_desc", "Дальний срок"],
    ]],
  ];
  const results = el("section", "panel table-wrap");
  results.setAttribute("aria-label", "Список задач");
  form.append(searchField);
  for (const [label, name, choices] of selects) {
    form.append(field(label, selectField(name, choices, filters[name])));
  }
  function refresh() {
    clearTimeout(searchTimer);
    loadTasks(results);
  }
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    refresh();
  });
  form.addEventListener("change", (event) => {
    filters[event.target.name] = event.target.value;
    refresh();
  });
  search.addEventListener("input", () => {
    filters.search = search.value;
    listRequest?.abort();
    clearTimeout(searchTimer);
    searchTimer = setTimeout(refresh, 250);
  });
  view.replaceChildren(form, results);
  refresh();
}

async function loadTasks(results) {
  listRequest?.abort();
  listRequest = new AbortController();
  const { signal } = listRequest;
  const params = new URLSearchParams(Object.entries(filters).filter(([, value]) => value));
  results.replaceChildren(loading());
  results.setAttribute("aria-busy", "true");
  try {
    const tasks = await api("/tasks?" + params, { signal });
    if (signal.aborted) return;
    if (tasks.length) {
      results.replaceChildren(taskTable(tasks));
    } else {
      const filtered = filters.search.trim() || filters.status || filters.priority || filters.category_id;
      results.replaceChildren(filtered
        ? state("По этим условиям ничего не найдено.", { name: "search",
          action: () => { Object.assign(filters, { search: "", status: "", priority: "", category_id: "" }); renderTasks(); },
          label: "Сбросить фильтры" })
        : state("Список задач пока пуст.", { name: "tasks", action: () => taskForm(), label: "Создать задачу" }));
    }
  } catch (error) {
    if (!signal.aborted) results.replaceChildren(state(error.message, { name: "alert", action: () => loadTasks(results) }));
  } finally {
    if (!signal.aborted) results.setAttribute("aria-busy", "false");
  }
}

function badge(value, colors, labels) {
  return el("span", "badge " + colors[value], labels[value]);
}

function taskTable(tasks) {
  const headings = ["Задача", "Статус", "Приоритет", "Категория", "Срок", "Открыть"];
  const header = el("thead", "", el("tr", "", ...headings.map((label) => {
    const cell = el("th", "", label);
    cell.scope = "col";
    return cell;
  })));
  const body = el("tbody");
  for (const task of tasks) {
    const title = el("button", "text-button", task.title);
    title.type = "button";
    title.addEventListener("click", () => openTask(task.id));
    const first = el("td", "", title);
    if (task.description) first.append(el("p", "task-excerpt", task.description));
    body.append(el("tr", "", first,
      el("td", "", badge(task.status, statusColors, statusLabels)),
      el("td", "", badge(task.priority, priorityColors, priorityLabels)),
      el("td", "", categoryLabel(findCategory(task))),
      el("td", "", deadline(task)),
      el("td", "", button("", () => openTask(task.id), { name: "chevron", title: "Открыть задачу «" + task.title + "»" })),
    ));
  }
  return el("table", "task-table", header, body);
}

function renderCategories() {
  if (!categories.length) {
    view.replaceChildren(el("section", "panel", state("У вас пока нет категорий.", {
      name: "tag", action: () => categoryForm(), label: "Создать категорию",
    })));
    return;
  }
  view.replaceChildren(el("div", "category-grid", ...categories.map((category) => el("article", "panel category-card",
    el("h2", "", categoryLabel(category)),
    el("div", "category-actions",
      button("", () => categoryForm(category), { name: "edit", title: "Редактировать «" + category.name + "»" }),
      button("", () => deleteCategory(category), { name: "trash", title: "Удалить «" + category.name + "»" }),
    ),
  ))));
}

function detail(label, value) {
  return el("div", "", el("dt", "", label), el("dd", "", value));
}

function bindSubmit(form, label, handle, { modal = false } = {}) {
  const submit = button(label, null, { type: "primary" });
  submit.type = "submit";
  const error = el("p", "form-error");
  error.hidden = true;
  error.setAttribute("role", "alert");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (submit.disabled) return;
    const data = Object.fromEntries(new FormData(form));
    showFormError(form);
    submit.disabled = true;
    if (modal) dialogBusy = true;
    submit.textContent = "Подождите…";
    try {
      await handle(data);
    } catch (failure) {
      showFormError(form, failure.message);
    } finally {
      submit.disabled = false;
      submit.textContent = label;
      if (modal) dialogBusy = false;
    }
  });
  form.append(error);
  return submit;
}

function renderProfile() {
  const nameForm = el("form", "", field("Имя", inputField("name", "text", user.name, {
    required: true, maxLength: 80, autocomplete: "name",
  })));
  nameForm.append(bindSubmit(nameForm, "Сохранить имя", async (data) => {
    user = await api("/users/me", { method: "PATCH", data });
    nameForm.elements.name.value = user.name;
    updateAccount();
    toast("Имя обновлено.");
  }));
  const passwordForm = el("form", "",
    field("Текущий пароль", inputField("current_password", "password", "", {
      required: true, maxLength: 128, autocomplete: "current-password",
    })),
    field("Новый пароль", inputField("new_password", "password", "", {
      required: true, minLength: 8, maxLength: 128, autocomplete: "new-password", placeholder: "Не менее 8 символов",
    })),
  );
  passwordForm.append(bindSubmit(passwordForm, "Изменить пароль", async (data) => {
    const token = await api("/users/me/password", { method: "POST", data });
    session.save(token.access_token);
    passwordForm.reset();
    toast("Пароль изменён.");
  }));
  const info = el("section", "panel profile-card", el("h2", "", icon("user"), "Профиль"),
    el("dl", "profile-data", detail("Email", user.email),
      detail("Дата регистрации", fullDate.format(new Date(user.created_at)))), nameForm);
  const password = el("section", "panel profile-card", el("h2", "", icon("lock"), "Пароль"), passwordForm);
  view.replaceChildren(el("div", "profile-grid", info, password));
}

function showDialog(title, body) {
  dialogVersion++;
  $("#dialog-title").textContent = title;
  dialogBody.replaceChildren(body);
  if (!dialog.open) dialog.showModal();
  return dialogVersion;
}

function closeDialog(force = false) {
  if (dialogBusy && !force) return;
  dialogVersion++;
  dialog.close();
  editReturn = undefined;
}

async function openTask(id, savedMessage) {
  const version = showDialog("Карточка задачи", loading());
  try {
    const task = await api("/tasks/" + id);
    if (version !== dialogVersion) return;
    const details = el("dl", "details field-grid",
      detail("Статус", badge(task.status, statusColors, statusLabels)),
      detail("Приоритет", badge(task.priority, priorityColors, priorityLabels)),
      detail("Категория", categoryLabel(findCategory(task))),
      detail("Срок", task.deadline ? fullDate.format(new Date(task.deadline + "T12:00:00")) : "Без срока"),
      detail("Создана", fullDate.format(new Date(task.created_at))),
      detail("Обновлена", fullDate.format(new Date(task.updated_at))),
    );
    const controls = el("form", "", field("Изменить статус", selectField("status", Object.entries(statusLabels), task.status)));
    const submit = bindSubmit(controls, "Сохранить статус", async (data) => {
      await api("/tasks/" + task.id, { method: "PATCH", data });
      await navigate();
      await openTask(task.id, "Статус обновлён.");
    }, { modal: true });
    controls.append(el("div", "form-actions", submit));
    showDialog(task.title, el("div", "",
      savedMessage ? el("p", "inline-success", savedMessage) : document.createTextNode(""),
      el("p", "muted details-description", task.description || "Описание отсутствует."),
      details, controls,
      el("div", "form-actions",
        button("Удалить", () => confirmDelete(task.title, "Задача будет удалена.", "/tasks/" + task.id,
          "Задача удалена.", () => openTask(id)), { name: "trash" }),
        button("Редактировать", () => taskForm(task), { name: "edit" }),
      ),
    ));
    dialogBody.querySelector("select").focus();
  } catch (error) {
    if (version === dialogVersion) dialogBody.replaceChildren(state(error.message, {
      name: "alert", action: () => openTask(id, savedMessage),
    }));
  }
}

function taskForm(task) {
  editReturn = task ? () => openTask(task.id) : undefined;
  const description = el("textarea");
  description.name = "description";
  description.maxLength = 4000;
  description.value = task?.description ?? "";
  const form = el("form", "",
    field("Название", inputField("title", "text", task?.title, { required: true, maxLength: 160 })),
    field("Описание", description),
    el("div", "field-grid",
      field("Статус", selectField("status", Object.entries(statusLabels), task?.status ?? "todo")),
      field("Приоритет", selectField("priority", Object.entries(priorityLabels), task?.priority ?? "medium")),
      field("Категория", selectField("category_id", categoryChoices("Без категории"), String(task?.category_id ?? ""))),
      field("Срок", inputField("deadline", "date", task?.deadline ?? "")),
    ),
  );
  const submit = bindSubmit(form, task ? "Сохранить" : "Создать", async (data) => {
    data.deadline ||= null;
    data.category_id = data.category_id ? Number(data.category_id) : null;
    const saved = await api(task ? "/tasks/" + task.id : "/tasks", { method: task ? "PATCH" : "POST", data });
    editReturn = undefined;
    if (!task) closeDialog(true);
    await navigate();
    if (task) await openTask(saved.id, "Изменения сохранены.");
    else toast("Задача создана.");
  }, { modal: true });
  form.append(el("div", "form-actions", button("Отмена", cancelDialog), submit));
  showDialog(task ? "Редактировать задачу" : "Новая задача", form);
  form.elements.title.focus();
}

function categoryForm(category) {
  const form = el("form", "",
    field("Название", inputField("name", "text", category?.name, { required: true, maxLength: 60 })),
    field("Цвет", inputField("color", "color", category?.color ?? "#6957d5")),
  );
  const submit = bindSubmit(form, "Сохранить", async (data) => {
    await api(category ? "/categories/" + category.id : "/categories", { method: category ? "PATCH" : "POST", data });
    closeDialog(true);
    await navigate();
    toast(category ? "Категория обновлена." : "Категория создана.");
  }, { modal: true });
  form.append(el("div", "form-actions", button("Отмена", cancelDialog), submit));
  showDialog(category ? "Редактировать категорию" : "Новая категория", form);
  form.elements.name.focus();
}

function deleteCategory(category) {
  confirmDelete(category.name, "Задачи сохранятся без категории.", "/categories/" + category.id, "Категория удалена.");
}

function confirmDelete(title, message, path, success, back) {
  editReturn = back;
  const form = el("form", "", el("p", "muted", "Удалить «" + title + "»? " + message));
  const submit = bindSubmit(form, "Удалить", async () => {
    await api(path, { method: "DELETE" });
    closeDialog(true);
    await navigate();
    toast(success);
  }, { modal: true });
  submit.className = "button danger";
  const cancel = button("Отмена", cancelDialog);
  form.append(el("div", "form-actions", cancel, submit));
  showDialog("Подтверждение удаления", form);
  cancel.focus();
}

function cancelDialog() {
  if (dialogBusy) return;
  const back = editReturn;
  editReturn = undefined;
  if (back) back();
  else closeDialog();
}

$("#dialog-close").addEventListener("click", cancelDialog);
dialog.addEventListener("cancel", (event) => {
  event.preventDefault();
  cancelDialog();
});
$("#logout").addEventListener("click", () => {
  session.clear();
  location.replace("/login");
});
pageAction.addEventListener("click", () => route === "categories" ? categoryForm() : taskForm());

async function start() {
  if (!session.read()) {
    location.replace("/login");
    return;
  }
  const now = new Date();
  $("#today").textContent = headerDate.format(now);
  $("#today").dateTime = dateKey(now);
  try {
    user = await api("/users/me");
    updateAccount();
    window.addEventListener("hashchange", navigate);
    await navigate();
  } catch (error) {
    $("#main").setAttribute("aria-busy", "false");
    pageAction.disabled = true;
    view.replaceChildren(el("section", "panel", state(error.message, { name: "alert", action: start })));
  }
}

pageAction.disabled = true;
start();
