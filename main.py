import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta

# 1. Загрузка Excel-файла
try:
    cars_df = pd.read_excel('datasetNew.xlsx')
except FileNotFoundError:
    print("Файл 'datasetNew.xlsx' не найден. Проверьте, что файл находится в папке с main.py.")
    exit()
except Exception as e:
    print(f"Ошибка при загрузке файла: {e}")
    exit()

# 2. Проверка наличия необходимых столбцов
required_columns = ['make', 'model', 'trim', 'sellingprice', 'saledate']
missing_columns = [col for col in required_columns if col not in cars_df.columns]
if missing_columns:
    print(f"Ошибка: В файле отсутствуют столбцы: {missing_columns}")
    exit()

# 3. Извлечение данных
# Средняя стоимость товара (X)
X = cars_df['sellingprice'].mean()
print(f"Средняя стоимость (X): {X}")
discount_threshold = 2 * X  # Порог для 5% скидки

# Обработка столбцов для создания Product
cars_df['make'] = cars_df['make'].fillna('Unknown').astype(str)
cars_df['model'] = cars_df['model'].fillna('Unknown').astype(str)
cars_df['trim'] = cars_df['trim'].fillna('Unknown').astype(str)
cars_df['Product'] = cars_df['make'] + ' ' + cars_df['model'] + ' ' + cars_df['trim']
products = cars_df[['Product', 'sellingprice']].to_dict('records')

# Диапазон дат из saledate
try:
    cars_df['saledate'] = pd.to_datetime(cars_df['saledate'], format='%a %b %d %Y %H:%M:%S GMT%z (%Z)', errors='coerce')
    start_date = cars_df['saledate'].min()
    end_date = cars_df['saledate'].max()
    if pd.isna(start_date) or pd.isna(end_date):
        print("Предупреждение: Не удалось распарсить даты. Используется диапазон 2014–2015.")
        start_date = datetime(2014, 1, 1)
        end_date = datetime(2015, 12, 31)
except Exception as e:
    print(f"Ошибка при парсинге дат: {e}. Используется диапазон 2014–2015.")
    start_date = datetime(2014, 1, 1)
    end_date = datetime(2015, 12, 31)
print(f"Диапазон дат: {start_date} до {end_date}")

# 4. Создание списка пользователей
num_users = 2000
users = pd.DataFrame({
    'UserID': range(1, num_users + 1),
    'Name': [f'User_{i}' for i in range(1, num_users + 1)],
    'Discount': [0.0] * num_users  # Изначально скидка 0%
})

# 5. Создание таблицы заказов
num_orders = 1283
orders = pd.DataFrame({
    'OrderID': range(1, num_orders + 1),
    'UserID': np.random.choice(users['UserID'], size=num_orders),
})

# Подтягиваем имена пользователей
orders = orders.merge(users[['UserID', 'Name']], on='UserID', how='left')

# 6. Добавляем товары, цены и количество
random_products = random.choices(products, k=num_orders)
orders['Product'] = [p['Product'] for p in random_products]
orders['Price'] = [p['sellingprice'] for p in random_products]
orders['Quantity'] = np.random.randint(1, 4, size=num_orders)

# 7. Назначаем скидки
# Сначала назначаем скидки на основе общей суммы заказов
orders['TotalPrice'] = orders['Price'] * orders['Quantity']  # Цена без скидки
user_spending = orders.groupby('UserID')['TotalPrice'].sum().reset_index()

# Рассчитываем скидку: 5% за каждые 2*X рублей
users['Discount'] = (user_spending['TotalPrice'] // discount_threshold) * 0.05

# Ограничиваем скидки, чтобы соответствовать условиям: 20 пользователей с 5%, 102 с 10%
discount_counts = users['Discount'].value_counts()
if discount_counts.get(0.05, 0) > 20:
    # Оставляем только 20 пользователей с 5%
    users_with_5 = users[users['Discount'] == 0.05].sample(20).index
    users.loc[~users.index.isin(users_with_5) & (users['Discount'] == 0.05), 'Discount'] = 0.0

if discount_counts.get(0.10, 0) > 102:
    # Оставляем только 102 пользователя с 10%
    users_with_10 = users[users['Discount'] == 0.10].sample(102).index
    users.loc[~users.index.isin(users_with_10) & (users['Discount'] == 0.10), 'Discount'] = 0.0
elif discount_counts.get(0.10, 0) < 102:
    # Добавляем пользователей до 102 с 10%
    users_no_10 = users[users['Discount'] < 0.10].sample(102 - discount_counts.get(0.10, 0)).index
    users.loc[users_no_10, 'Discount'] = 0.10

# Назначаем скидки 15% для 334 заказов
discount_15_indices = random.sample(list(orders.index), 334)
orders['Discount'] = 0.0  # Изначально 0%
orders.loc[discount_15_indices, 'Discount'] = 0.15

# Обновляем скидки в заказах на основе пользователей
orders = orders.merge(users[['UserID', 'Discount']].rename(columns={'Discount': 'UserDiscount'}), on='UserID', how='left')
orders['Discount'] = orders[['Discount', 'UserDiscount']].max(axis=1)  # Берем максимум между скидкой заказа и пользователя
orders = orders.drop(columns=['UserDiscount'])

# 8. Рассчитываем итоговую стоимость с учетом скидки
orders['TotalPrice'] = orders['Price'] * orders['Quantity'] * (1 - orders['Discount'])

# 9. Назначаем способы доставки (472 самовывоза)
delivery_methods = ['Pickup'] * 472 + ['Delivery'] * (num_orders - 472)
random.shuffle(delivery_methods)
orders['DeliveryMethod'] = delivery_methods

# 10. Назначаем статусы заказов
statuses = (['Paid'] * 85 +
            ['Canceled_Mismatch'] * 383 +
            ['Canceled_Error'] * 102 +
            ['Delivered'] * (num_orders - 85 - 383 - 102))
random.shuffle(statuses)
orders['Status'] = statuses

# 11. Генерируем даты заказов
try:
    date_delta = (end_date - start_date).days
    orders['OrderDate'] = [start_date + timedelta(days=random.randint(0, date_delta)) for _ in range(num_orders)]
    orders['OrderDate'] = orders['OrderDate'].dt.strftime('%Y-%m-%d')
except Exception as e:
    print(f"Ошибка при генерации дат: {e}. Используется текущая дата.")
    orders['OrderDate'] = datetime.now().strftime('%Y-%m-%d')

# 12. Сохранение результата
orders.to_csv('orders.csv', index=False)
users.to_csv('users.csv', index=False)
print("Таблица заказов сохранена в 'orders.csv'")
print(orders.head())