from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.views import View
from .models import *

# ===================== SALES =====================
class SalesView(LoginRequiredMixin, View):
    login_url = 'login'

    def get(self, request):
        sales = Sale.objects.filter(branch=request.user.branch).order_by('-created_at')
        products = Product.objects.filter(branch=request.user.branch).order_by('name')
        clients = Client.objects.filter(branch=request.user.branch).order_by('name')

        search = request.GET.get('search')
        if search:
            sales = sales.filter(
                Q(product__name__icontains=search) |
                Q(product__brand__icontains=search) |
                Q(client__name__icontains=search) |
                Q(client__shop_name__icontains=search)
            )

        context = {
            'search': search,
            'sales': sales,
            'products': products,
            'clients': clients,
        }
        return render(request, 'sales.html', context)

    def post(self, request):
        product = get_object_or_404(Product, id=request.POST['product_id'])
        quantity = float(request.POST.get('quantity')) if request.POST.get('quantity') else None
        debt = float(request.POST.get('debt_price')) if request.POST.get('debt_price') else None
        total_price = float(request.POST.get('total_price')) if request.POST.get('total_price') else None
        client = get_object_or_404(Client, id=request.POST['client_id'])
        paid = float(request.POST.get('paid_price')) if request.POST.get('paid_price') else None

        # check product quantity
        context = self.check_enought_product(product, quantity)
        if context:
            return render(request, 'warning.html', context)

        # debt and paid = not None
        if debt and paid:
            total_price = debt + paid

        # calculate total_price
        if not total_price:
            total_price = product.price * quantity

        # paid and debt = None
        if not paid and not debt:
            paid = total_price

        # debt = None
        if not debt and paid:
            debt = total_price - paid

        # paid = None
        if not paid and debt:
            paid = total_price - debt

        Sale.objects.create(
            product=product,
            client=client,
            quantity=quantity,
            total_price=total_price,
            paid_price=paid,
            debt_price=debt,
            user=request.user,
            branch=request.user.branch,
        )

        # sub product quantity
        product.quantity -= quantity
        product.save()

        # add client debt
        client.debt += debt
        client.save()

        return redirect('sales')

    def check_enought_product(self, product, quantity):
        if product.quantity < quantity:
            return {
                'warning_message': f"{product.name} so'ralgan miqdorda mavjud emas! Mavjud: {product.quantity} - {product.unit}",
                'warning_title': "Mahsulot yetarli emas",
                'back_url': 'sales'
            }
        return None


class SaleUpdateView(LoginRequiredMixin, View):
    login_url = 'login'

    def get(self, request, pk):
        sale = get_object_or_404(Sale, pk=pk)
        products = Product.objects.filter(branch=request.user.branch)
        clients = Client.objects.filter(branch=request.user.branch)

        context = {
            'sale': sale,
            'products': products,
            'clients': clients,
        }
        return render(request, 'sale-update.html', context)

    def post(self, request, pk):
        sale = get_object_or_404(Sale, pk=pk)
        sale.product = get_object_or_404(Product, id=request.POST['product_id'])
        sale.client = get_object_or_404(Client, id=request.POST['client_id'])
        sale.quantity = request.POST['quantity']
        sale.total_price = request.POST['total_price']
        sale.paid_price = request.POST['paid_price']
        sale.debt_price = request.POST['debt_price']
        sale.save()
        return redirect('sales')


class SaleDeleteView(LoginRequiredMixin, View):
    login_url = 'login'

    def get(self, request, pk):
        sale = get_object_or_404(Sale, pk=pk)
        return render(request, 'sale-delete.html', {'sale': sale})

    def post(self, request, pk):
        sale = get_object_or_404(Sale, pk=pk)
        sale.delete()
        return redirect('sales')


# ===================== IMPORT PRODUCT =====================
class ImportProductView(LoginRequiredMixin, View):
    login_url = 'login'

    def get(self, request):
        import_products = ImportProduct.objects.filter(branch=request.user.branch).order_by('-created_at')
        products = Product.objects.filter(branch=request.user.branch).order_by('name')

        search = request.GET.get('search')
        if search:
            import_products = import_products.filter(
                Q(product__name__icontains=search) |
                Q(product__brand__icontains=search)
            )

        context = {
            'search': search,
            'import_products': import_products,
            'products': products,
        }
        return render(request, 'import-products.html', context)

    def post(self, request):
        product = get_object_or_404(Product, id=request.POST['product_id'])
        quantity = float(request.POST.get('quantity'))
        buy_price = float(request.POST.get('buy_price'))

        ImportProduct.objects.create(
            product=product,
            quantity=quantity,
            buy_price=buy_price,
            total_price=quantity*buy_price,
            user=request.user,
            branch=request.user.branch,
        )

        product.quantity += quantity
        product.save()
        return redirect('imports')


class ImportProductUpdateView(LoginRequiredMixin, View):
    login_url = 'login'

    def get(self, request, pk):
        imp = get_object_or_404(ImportProduct, pk=pk)
        return render(request, 'import-product-update.html', {'import_product': imp})

    def post(self, request, pk):
        imp = get_object_or_404(ImportProduct, pk=pk)
        product = imp.product

        old_quantity = imp.quantity
        new_quantity = float(request.POST.get('quantity'))
        new_buy_price = float(request.POST.get('buy_price'))

        # product quantity ni to'g'rilash
        product.quantity = product.quantity - old_quantity + new_quantity
        product.save()

        # update qilish
        imp.quantity = new_quantity
        imp.buy_price = new_buy_price
        imp.total_price = new_quantity * new_buy_price
        imp.save()

        return redirect('imports')


class ImportProductDeleteView(LoginRequiredMixin, View):
    login_url = 'login'

    def get(self, request, pk):
        imp = get_object_or_404(ImportProduct, pk=pk)
        return render(request, 'import-product-delete.html', {'import_product': imp})

    def post(self, request, pk):
        imp = get_object_or_404(ImportProduct, pk=pk)
        product = imp.product

        product.quantity -= imp.quantity
        product.save()
        imp.delete()
        return redirect('imports')


# ===================== PAY DEBTS =====================
class PayDebtsView(LoginRequiredMixin, View):
    login_url = 'login'

    def get(self, request):
        pay_debts = PayDebt.objects.filter(branch=request.user.branch).order_by('-created_at')
        clients = Client.objects.filter(branch=request.user.branch).order_by('name')

        search = request.GET.get('search')
        if search:
            clients = clients.filter(
                Q(name__icontains=search) |
                Q(shop_name__icontains=search)
            )

        context = {
            'pay_debts': pay_debts,
            'clients': clients,
            'search': search
        }
        return render(request, 'pay-debts.html', context)

    def post(self, request):
        client = get_object_or_404(Client, id=request.POST.get('client_id'))
        price = float(request.POST.get('price')) if request.POST.get('price') else None

        if not price or price == 0:
            return redirect('pay-debts')

        PayDebt.objects.create(
            client=client,
            branch=request.user.branch,
            price=price,
            description=request.POST.get('description'),
            user=request.user,
        )

        client.debt -= price
        client.save()
        return redirect('pay-debts')
