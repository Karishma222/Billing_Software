from django.shortcuts import render

def report_hub(request):
    return render(request, 'report/report_hub.html')

def report_view(request):
    return render(request, 'report/report_view.html')