from datetime import date, timedelta

import pytest


def test_create_and_list_task(client, headers, task, category):
    response = client.post("/api/tasks", headers=headers, json={
        "title": "Сделать презентацию", "category_id": category["id"], "deadline": "2027-01-21",
    })
    assert response.status_code == 201
    assert response.json()["status"] == "todo"
    assert response.json()["priority"] == "medium"
    assert response.json()["category_id"] == category["id"]
    tasks = client.get("/api/tasks", headers=headers).json()
    assert [item["id"] for item in tasks] == [response.json()["id"], task["id"]]


def test_read_update_delete_task(client, headers, task):
    path = f"/api/tasks/{task['id']}"
    assert client.get(path, headers=headers).json() == task
    response = client.patch(path, headers=headers, json={"status": "in_progress", "deadline": "2027-01-21"})
    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"
    assert response.json()["title"] == task["title"]
    assert client.patch(path, headers=headers, json={"deadline": None}).json()["deadline"] is None
    deleted = client.delete(path, headers=headers)
    assert deleted.status_code == 204 and deleted.content == b""
    assert client.get(path, headers=headers).status_code == 404


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_other_users_task_is_hidden(client, other_headers, task, method):
    response = client.request(method, f"/api/tasks/{task['id']}", headers=other_headers,
                              json={"title": "Чужая задача"} if method == "PATCH" else None)
    assert response.status_code == 404


@pytest.mark.parametrize("body", [{"title": "   "}, {"status": "unknown"}, {"priority": None}])
def test_invalid_task_update(client, headers, task, body):
    assert client.patch(f"/api/tasks/{task['id']}", headers=headers, json=body).status_code == 422


def test_search_filter_and_sort(client, headers, category, other_headers):
    for title, description, status, deadline in [
        ("ОТЧЁТ 100%", "", "todo", "2027-03-15"),
        ("Семинар", "Подготовить отчёт", "todo", "2027-03-10"),
        ("Другой отчёт", "", "completed", "2027-03-09"),
        ("Отчёт без срока", "", "todo", None),
    ]:
        response = client.post("/api/tasks", headers=headers, json={
            "title": title, "description": description, "status": status, "priority": "high",
            "deadline": deadline, "category_id": category["id"],
        })
        assert response.status_code == 201
    assert client.get("/api/tasks", headers=other_headers).json() == []
    params = {
        "search": "отчёт", "status": "todo", "priority": "high",
        "category_id": category["id"], "sort": "deadline_asc",
    }
    result = client.get("/api/tasks", headers=headers, params=params).json()
    assert [task["title"] for task in result] == ["Семинар", "ОТЧЁТ 100%", "Отчёт без срока"]
    result = client.get("/api/tasks", headers=headers, params={"search": "%"}).json()
    assert [task["title"] for task in result] == ["ОТЧЁТ 100%"]
    result = client.get("/api/tasks", headers=headers, params={"sort": "created_asc"}).json()
    assert [task["id"] for task in result] == sorted(task["id"] for task in result)


def test_categories_and_delete_preserves_task(client, headers, task, category):
    assert client.get("/api/categories", headers=headers).json() == [category]
    category_path = f"/api/categories/{category['id']}"
    task_path = f"/api/tasks/{task['id']}"
    assert client.patch(category_path, headers=headers, json={"name": "Практика"}).json()["name"] == "Практика"
    assert client.patch(task_path, headers=headers, json={"category_id": category["id"]}).status_code == 200
    assert client.delete(category_path, headers=headers).status_code == 204
    assert client.get(task_path, headers=headers).json()["category_id"] is None


def test_other_category_cannot_be_modified_or_assigned(client, headers, other_headers, task, category):
    category_id = category["id"]
    assert client.get("/api/categories", headers=other_headers).json() == []
    assert client.patch(f"/api/categories/{category_id}", headers=other_headers, json={"name": "Чужая"}).status_code == 404
    assert client.delete(f"/api/categories/{category_id}", headers=other_headers).status_code == 404
    assert client.post("/api/tasks", headers=other_headers, json={"title": "Тест", "category_id": category_id}).status_code == 404
    foreign = client.post("/api/categories", headers=other_headers, json={"name": "Чужая"}).json()
    assert client.patch(f"/api/tasks/{task['id']}", headers=headers, json={"category_id": foreign["id"]}).status_code == 404


def test_stats(client, headers, other_headers):
    path = "/api/stats"
    assert client.get(path, headers=headers).json()["completion_percent"] == 0
    today = date(2026, 12, 13)
    for title, status, offset in [
        ("Просроченная", "in_progress", -1),
        ("Готовая", "completed", -2),
        ("Скоро", "todo", 1),
        ("Сегодня", "in_progress", 0),
    ]:
        assert client.post("/api/tasks", headers=headers, json={
            "title": title, "status": status, "deadline": str(today + timedelta(days=offset)),
        }).status_code == 201
    assert client.post("/api/tasks", headers=other_headers, json={"title": "Чужая"}).status_code == 201
    result = client.get(path, headers=headers, params={"today": str(today)}).json()
    assert {key: value for key, value in result.items() if key != "upcoming"} == {
        "total": 4, "completed": 1, "in_progress": 2, "todo": 1, "overdue": 1, "completion_percent": 25,
    }
    assert [task["title"] for task in result["upcoming"]] == ["Сегодня", "Скоро"]
