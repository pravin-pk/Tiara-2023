from django.urls import path

from . import views

urlpatterns = [
    path('', views.hello, name='hello'),
    path('pay/', views.make_payment, name='pay'),
    path('checkout/', views.checkout, name='checkout'),
    path('verify_payment/', views.verify_payment, name='verify_payment'),
    path('dataman/', views.dataman, name='dataman'),
    path('event_input/', views.event_input, name='event_input'),
    path('technical_data/', views.technical_data, name='technical_data'),
    path('cultural_data/', views.cultural_data, name='cultural_data'),
    path('non_technical_data/', views.non_technical_data, name='non_technical_data'),
    path('mega_data/', views.mega_data, name='mega_data'),
    path('send_mail/', views.mail_services, name='send_mail'),
    path('show_solo_events/', views.show_solo_events, name='show_solo_events'),
    path('show_bot_events/', views.show_bot_events, name='show_bot_events'),
    path('core_team/', views.core_team, name='core_team'),
    path('schedule/', views.schedule, name='schedule'),
    path('get_participants/', views.get_participants, name='get_participants'),
    path('get_eventwise/', views.get_eventwise, name='get_eventwise'),
    path('verify_participant/', views.verify_participant, name='verify_participant'),
    # path('update_participants_events/', views.update_participants_events, name='update_participants_events'),
    # path('get_participants_events/', views.get_participants_events, name='get_participants_events'),
    path('BqiziarmkMdmvbCxlibmtqvsnwzZmoqabzibqwvLmas', views.get_participants_events, name='get_participants_events'),
    path('BqiziarmkMdmvbCxlibmtqvsKwvnqzuibqwvnwzZmoqabzibqwvLmas/', views.update_participants_events, name='update_participants_events'),
    # path('checkIn/', views.checkIn, name='checkIn'),
    #remove later
    path('test_mail_services/', views.test_mail_services, name='test_mail_services'),
    path('gen_events/', views.gen_events, name='gen_events'),
    path('except_sjec', views.except_sjec, name='except_sjec'),
    # path('test_ticket/',views.generate_ticket,name='generate_ticket'),
]