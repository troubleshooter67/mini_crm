import os
import json
import uuid
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
# Секретный ключ нужен для работы механизма всплывающих уведомлений (flash-сообщений)
app.secret_key = 'temporary-secret-key-for-development'

# Путь к файлу, где будут храниться заявки
DATA_FILE = 'leads.json'

# --- Вспомогательные функции для работы с базой данных (JSON) ---

def load_leads():
    """Загружает список заявок из JSON-файла."""
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError:
        # Если файл поврежден или пуст, возвращаем пустой список
        return []

def save_leads(leads):
    """Сохраняет список заявок в JSON-файл."""
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(leads, f, ensure_ascii=False, indent=4)

# --- Маршруты (Routes) ---

@app.route('/', methods=['GET', 'POST'])
def index():
    """Главная страница: форма отправки заявки для клиента."""
    if request.method == 'POST':
        # Получаем данные из полей формы
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        comment = request.form.get('comment', '').strip()
        service = request.form.get('service', '').strip()

        # Простая валидация на заполненность обязательных полей
        if not name or not phone or not service:
            flash('Пожалуйста, заполните все обязательные поля.', 'error')
            return redirect(url_for('index'))

        # Формируем структуру новой заявки
        new_lead = {
            'id': str(uuid.uuid4()),  # Генерируем уникальный ID
            'name': name,
            'phone': phone,
            'comment': comment,
            'service': service,
            'status': 'new',  # Возможные статусы: new, in_progress, completed
            'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }

        # Сохраняем заявку
        leads = load_leads()
        leads.append(new_lead)
        save_leads(leads)

        flash('Ваша заявка успешно отправлена!', 'success')
        return redirect(url_for('index'))

    return render_template('index.html')


@app.route('/admin')
def admin():
    """Панель администратора: отображение списка, поиск и фильтрация."""
    leads = load_leads()

    # Получаем параметры фильтрации из URL-адреса (например, /admin?status=new)
    status_filter = request.args.get('status', '').strip()
    search_query = request.args.get('search', '').strip().lower()

    # Фильтрация по статусу
    if status_filter:
        leads = [lead for lead in leads if lead['status'] == status_filter]

    # Поиск по имени или номеру телефона
    if search_query:
        leads = [
            lead for lead in leads
            if search_query in lead['name'].lower() or search_query in lead['phone'].lower()
        ]

    # Сортируем заявки: сначала новые (по дате создания)
    leads = sorted(leads, key=lambda x: x['created_at'], reverse=True)

    return render_template(
        'admin.html', 
        leads=leads, 
        current_status=status_filter, 
        search_query=search_query
    )


@app.route('/admin/lead/<lead_id>')
def view_lead(lead_id):
    """Просмотр одной конкретной заявки."""
    leads = load_leads()
    # Ищем нужную заявку по уникальному ID
    lead = next((l for l in leads if l['id'] == lead_id), None)
    
    if not lead:
        flash('Заявка не найдена.', 'error')
        return redirect(url_for('admin'))
        
    return render_template('view_lead.html', lead=lead)


@app.route('/admin/update-status/<lead_id>', methods=['POST'])
def update_status(lead_id):
    """Изменение статуса заявки."""
    new_status = request.form.get('status')
    
    # Защита: проверяем, что передан корректный статус
    if new_status not in ['new', 'in_progress', 'completed']:
        flash('Недопустимый статус заявки.', 'error')
        return redirect(url_for('admin'))

    leads = load_leads()
    lead_found = False
    
    for lead in leads:
        if lead['id'] == lead_id:
            lead['status'] = new_status
            lead_found = True
            break

    if lead_found:
        save_leads(leads)
        flash('Статус заявки обновлен!', 'success')
    else:
        flash('Заявка не найдена.', 'error')

    # Перенаправляем обратно на просмотр этой же заявки
    return redirect(url_for('view_lead', lead_id=lead_id))


if __name__ == '__main__':
    # Запуск локального сервера разработки
    app.run(debug=True, port=5000)