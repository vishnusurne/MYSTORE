from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from .forms import UserRegistrationForm, CheckoutForm



from django.core.paginator import Paginator

from .models import Category, Product, CartItem, Order, OrderItem
from .forms import CheckoutForm
from reportlab.pdfgen import canvas


@login_required
def invoice_pdf(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="invoice_{order.id}.pdf"'

    p = canvas.Canvas(response)

    y = 800  # vertical position

    # Invoice Header
    p.setFont("Helvetica-Bold", 22)
    p.drawString(100, y, "Mystore Invoice")
    y -= 40

    p.setFont("Helvetica", 12)
    p.drawString(100, y, f"Order ID: {order.id}")
    y -= 20

    p.drawString(100, y, f"Date: {order.created_at.strftime('%d-%m-%Y')}")
    y -= 20

    p.drawString(100, y, f"Customer: {order.user.username}")
    y -= 30

    # Payment Info
    p.setFont("Helvetica-Bold", 14)
    p.drawString(100, y, "Payment Details")
    y -= 20

    p.setFont("Helvetica", 12)
    p.drawString(110, y, f"Method: {order.payment_method}")
    y -= 20

    if order.upi_id:
        p.drawString(110, y, f"UPI ID: {order.upi_id}")
        y -= 20

    if order.card_last4:
        p.drawString(110, y, f"Card ending: **** **** **** {order.card_last4}")
        y -= 20

    y -= 20

    # Shipping Address
    p.setFont("Helvetica-Bold", 14)
    p.drawString(100, y, "Shipping Address:")
    y -= 20

    p.setFont("Helvetica", 12)
    for line in order.shipping_address.split('\n'):
        p.drawString(110, y, line)
        y -= 18

    y -= 20

    # Order Items
    p.setFont("Helvetica-Bold", 14)
    p.drawString(100, y, "Items:")
    y -= 25

    p.setFont("Helvetica", 12)
    for item in order.items.all():
        p.drawString(110, y, f"{item.product.name} x {item.quantity}  —  ₹{item.subtotal}")
        y -= 20

    y -= 20

    # Total
    p.setFont("Helvetica-Bold", 14)
    p.drawString(100, y, f"Total Amount: ₹{order.total_amount}")

    p.showPage()
    p.save()
    return response


@login_required
def home(request):
    return product_list(request)


from django.core.paginator import Paginator

def product_list(request):
    categories = Category.objects.all().order_by('name')
    products = Product.objects.select_related('category').all()

    # 1️⃣ Category filter
    category = request.GET.get('category')
    if category:
        products = products.filter(category__slug=category)

    # 2️⃣ Price filter
    price = request.GET.get('price')
    if price == "lt1000":
        products = products.filter(price__lt=1000)
    elif price == "1000to5000":
        products = products.filter(price__gte=1000, price__lte=5000)
    elif price == "gt5000":
        products = products.filter(price__gt=5000)

    # 3️⃣ Sorting
    sort = request.GET.get('sort')
    if sort == "low":
        products = products.order_by("price")
    elif sort == "high":
        products = products.order_by("-price")
    else:
        products = products.order_by("-created_at")

    # 4️⃣ Pagination
    paginator = Paginator(products, 8)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(request, "shop/product_list.html", {
        "categories": categories,
        "page_obj": page_obj,
        "selected_cat": category,
        "price_filter": price,
        "sort_filter": sort,
    })


def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return render(request, 'shop/product_detail.html', {'product': product})


def category_products(request, slug):
    category = get_object_or_404(Category, slug=slug)
    products = Product.objects.filter(category=category).order_by('-created_at')
    paginator = Paginator(products, 8)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'categories': Category.objects.all().order_by('name'),
        'page_obj': page_obj,
        'selected_category': slug,
        'current_category': category,
    }
    return render(request, 'shop/product_list.html', context)


@login_required
def cart_detail(request):
    items = CartItem.objects.filter(user=request.user).select_related('product')
    total = sum(item.subtotal for item in items)
    return render(request, 'shop/cart.html', {'items': items, 'total': total})


@login_required
def cart_add(request, pk):
    product = get_object_or_404(Product, pk=pk)
    item, created = CartItem.objects.get_or_create(user=request.user, product=product)
    item.quantity += 1
    item.save()
    messages.success(request, f'Added {product.name} to cart')
    return redirect('cart_detail')


@login_required
def cart_remove(request, pk):
    item = get_object_or_404(CartItem, pk=pk, user=request.user)
    item.delete()
    messages.info(request, 'Item removed from cart')
    return redirect('cart_detail')


@login_required
def cart_update(request):
    if request.method == 'POST':
        for key, value in request.POST.items():
            if key.startswith('quantity_'):
                try:
                    item_id = int(key.split('_')[1])
                    qty = int(value)
                except (ValueError, IndexError):
                    continue
                item = CartItem.objects.filter(pk=item_id, user=request.user).first()
                if item:
                    if qty <= 0:
                        item.delete()
                    else:
                        item.quantity = qty
                        item.save()
        messages.success(request, 'Cart updated')
    return redirect('cart_detail')



@login_required
def checkout(request):
    items = CartItem.objects.filter(user=request.user).select_related('product')
    if not items.exists():
        messages.error(request, 'Your cart is empty')
        return redirect('product_list')

    # Calculate total
    total = sum(item.subtotal for item in items)

    # COD rule: only allowed if >= ₹10,000
    cod_allowed = total >= 10000

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            payment = form.cleaned_data['payment_method']
            address = form.cleaned_data['shipping_address']
            upi_id = form.cleaned_data.get('upi_id')

            # Backend validation (cannot bypass COD rule)
            if payment == "COD" and not cod_allowed:
                messages.error(request, "Cash on Delivery is only available on orders of ₹10,000 or above.")
                return redirect("checkout")

            # Create order
            order = Order.objects.create(
                user=request.user,
                total_amount=total,
                payment_method=payment,
                shipping_address=address,
                upi_id=upi_id if payment == "UPI" else None,
                status="PAID" if payment != "COD" else "PENDING",
            )

            # Add order items
            for item in items:
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    quantity=item.quantity,
                    price=item.product.price,
                )

            items.delete()

            return redirect("invoice", order_id=order.id)

    else:
        form = CheckoutForm()

        # Hide COD option from dropdown if < ₹10,000
        if not cod_allowed:
            form.fields["payment_method"].choices = [
                ('UPI', 'UPI'),
                ('CARD', 'Card'),
            ]

    return render(request, "shop/checkout.html", {
        "form": form,
        "items": items,
        "total": total,
        "cod_allowed": cod_allowed,  # 👈 used in template for info message
    })



@login_required
def order_list(request):
    orders = Order.objects.filter(user=request.user).prefetch_related('items__product').order_by('-created_at')
    return render(request, 'shop/orders.html', {'orders': orders})


@login_required
def profile(request):
    user = request.user
    orders_count = user.orders.count()
    total_spent = sum(order.total_amount for order in user.orders.all())
    context = {
        'user_obj': user,
        'orders_count': orders_count,
        'total_spent': total_spent,
    }
    return render(request, 'shop/profile.html', context)


def login_view(request):
    if request.user.is_authenticated:
        return redirect('product_list')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('product_list')
        messages.error(request, 'Invalid username or password')
    return render(request, 'shop/login.html')


def logout_view(request):
    logout(request)
    return redirect('login')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('product_list')

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Registration successful. Please log in.')
            return redirect('login')
    else:
        form = UserRegistrationForm()
    return render(request, 'shop/register.html', {'form': form})


@login_required
def invoice(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, "shop/invoice.html", {"order": order})
