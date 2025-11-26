# Mystore - Django 5 Full-Stack E‑commerce Demo

This is a full-stack **Django 5** project designed for **final-round Python Full-Stack Developer interviews**.

## Features

- Django 5 + SQLite3
- Product catalog with categories
- Online product images (image URLs)
- Search and pagination
- User registration, login, logout
- Shopping cart (per user)
- Checkout with business rule:
  - **Cash on Delivery (COD) only for orders ≥ ₹1000**
- Orders & order history
- User profile summary (orders & total spent)
- Django admin with CRUD for categories, products, orders
- Bootstrap 5 UI

## Setup

```bash
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Then open: `http://127.0.0.1:8000/`

## Sample Data

Use Django admin at `/admin/` to create:

- Categories (e.g., Smartphones, Laptops, Audio)
- Products with `image_url` pointing to online images (e.g. product photos)

This project is structured to be easy to explain in interviews and demonstrates end-to-end full-stack capability with Django.
