
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json

from admins.models import RegisterUserTable


# --------------------------------------------------
# Base Page
# --------------------------------------------------
def BasePage(request):
    return render(request, 'base/base.html')


# --------------------------------------------------
# User Registration
# --------------------------------------------------
def RegisterUserPage(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        pswd = request.POST.get('pswd')
        address = request.POST.get('address')

        if RegisterUserTable.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')

        elif RegisterUserTable.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists.')

        else:
            RegisterUserTable.objects.create(
                username=username,
                email=email,
                password=pswd,
                address=address,
                is_active=True
            )
            messages.success(request, 'User Registered Successfully.')

        return redirect('register')

    return render(request, 'admins/register.html')


# --------------------------------------------------
# User Login
# --------------------------------------------------
def UserLoginPage(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        pswd = request.POST.get('password')

        try:
            user = RegisterUserTable.objects.get(
                username=username,
                password=pswd
            )

            if user.is_active:
                request.session['username'] = user.username
                request.session['email'] = user.email
                request.session['address'] = user.address

                return redirect('userhome')

            else:
                messages.error(
                    request,
                    'Your Account is not Activated. Please activate and try again.'
                )

        except RegisterUserTable.DoesNotExist:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'admins/login.html')


# --------------------------------------------------
# Admin Login
# --------------------------------------------------
def AdminLoginPage(request):
    if request.method == 'POST':
        usrid = request.POST.get('username')
        pswd = request.POST.get('password')

        if usrid == 'admin' and pswd == 'admin':
            request.session['admin'] = True
            return redirect('adminhome')

        else:
            messages.error(request, 'Please check your login details.')

    return render(request, 'admins/adminlogin.html')


# --------------------------------------------------
# Admin Home
# --------------------------------------------------
def adminhome(request):
    return render(request, 'admins/adminhome.html')


# --------------------------------------------------
# View All Users
# --------------------------------------------------
def ViewUserPage(request):
    users = RegisterUserTable.objects.all()
    return render(request, 'admins/userlist.html', {'users': users})


# --------------------------------------------------
# Activate User
# --------------------------------------------------
def UserActivateFunction(request, pk):
    user = get_object_or_404(RegisterUserTable, id=pk)
    user.is_active = True
    user.save()

    return redirect('userlist')


# --------------------------------------------------
# Deactivate User
# --------------------------------------------------
def UserDeactivateFunction(request, pk):
    user = get_object_or_404(RegisterUserTable, id=pk)
    user.is_active = False
    user.save()

    return redirect('userlist')


# --------------------------------------------------
# Edit User
# --------------------------------------------------
def user_edit(request, pk):
    user = get_object_or_404(RegisterUserTable, pk=pk)

    if request.method == 'POST':
        user.email = request.POST.get('email')
        user.address = request.POST.get('address')
        user.save()

        return redirect('userlist')

    return render(request, 'admins/userlist.html', {'user': user})


# --------------------------------------------------
# API Login
# --------------------------------------------------
@csrf_exempt
def api_login(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)

            username = data.get('username')
            password = data.get('password')

            user = RegisterUserTable.objects.get(
                username=username,
                password=password
            )

            if user.is_active:
                return JsonResponse({
                    'status': 'success',
                    'user': {
                        'id': user.id,
                        'username': user.username,
                        'email': user.email,
                        'address': user.address,
                        'role': 'user'
                    }
                })

            return JsonResponse({
                'status': 'error',
                'error': 'Account not active'
            }, status=403)

        except RegisterUserTable.DoesNotExist:
            return JsonResponse({
                'status': 'error',
                'error': 'Invalid credentials'
            }, status=401)

        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'error': str(e)
            }, status=500)

    return JsonResponse({'error': 'POST required'}, status=405)


# --------------------------------------------------
# API Registration
# --------------------------------------------------
@csrf_exempt
def api_register(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)

            username = data.get('username')
            email = data.get('email')
            password = data.get('password')
            address = data.get('address', '')

            if RegisterUserTable.objects.filter(username=username).exists():
                return JsonResponse({
                    'status': 'error',
                    'error': 'Username already exists'
                }, status=400)

            if RegisterUserTable.objects.filter(email=email).exists():
                return JsonResponse({
                    'status': 'error',
                    'error': 'Email already exists'
                }, status=400)

            user = RegisterUserTable.objects.create(
                username=username,
                email=email,
                password=password,
                address=address,
                is_active=True
            )

            return JsonResponse({
                'status': 'success',
                'user': {
                    'username': user.username,
                    'email': user.email
                }
            })

        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'error': str(e)
            }, status=500)

    return JsonResponse({'error': 'POST required'}, status=405)
