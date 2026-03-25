from django.shortcuts import render, redirect
from django.http import HttpResponse, HttpResponseRedirect
from django.core.mail import BadHeaderError, send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings


from rest_framework.response import Response
from rest_framework.decorators import  api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from django.views.decorators.csrf import csrf_exempt


import firebase_admin
from firebase_admin import credentials, firestore

import razorpay
import json
import random
import string
import time
import os
import qrcode
from multiprocessing.pool import ThreadPool
import io
# import pandas as pd

cred = credentials.Certificate("./tiara-2023-firebase-adminsdk.json")
firebase_admin.initialize_app(cred)
# app = firebase_admin.initialize_app()
db = firestore.client()

client = razorpay.Client(auth=(os.environ.get('RAZORPAY_KEY'), os.environ.get('RAZORPAY_SECRET')))

# Create your views here.
def hello(request):
    # print(firebase_admin.get_app().name)
    # return HttpResponse("Hello, world. You're at the tiara_23_backend index.")
    return render(request, 'indexspline.html')


@api_view(['POST'])
def make_payment(request):
    if request.method != 'POST':
        return Response(request.GET.dict())
    try:
        data = json.loads(request.body.decode('utf-8'))

        # data = request.POST.dict()
        amount = data['amount']
        info = data['info']
        receipt = f'T23-{int(time.time())}-'+''.join(random.choices(string.ascii_letters, k=2))
        order_details = client.order.create({
        "amount": int(amount)*100,
        "currency": "INR",
        "receipt": receipt,
        })
        db.collection(u'registrations-payment').document(receipt).set(order_details)
        db.collection(u'participants').document(receipt).set(info)
        # return render(request, 'pay.html', {'order_id': order_details['id'], 'amount': order_details['amount']})
        return Response({'order_id': order_details['id'], 'amount': order_details['amount']})
    except Exception:
        return HttpResponseRedirect(f'{settings.FRONTEND_URL}/404.html')


def checkout(request):
    return render(request, 'checkout.html')

# @csrf_exempt
@api_view(['POST'])
def verify_payment(request):
    if request.method != 'POST':
        return
    # data = json.loads(request.body)

    data = request.POST.dict()
    # data = json.loads(request.body.decode('utf-8'))
    # print(data)
    try:
        order_id = data['razorpay_order_id']
        payment_id = data['razorpay_payment_id']
        signature = data['razorpay_signature']
    except Exception:
        data = data['error[metadata]']
        order_id = json.loads(data)['order_id']
    try:
        client.utility.verify_payment_signature({
            'razorpay_order_id': order_id,
            'razorpay_payment_id': payment_id,
            'razorpay_signature': signature
        })
        docs = db.collection(u'registrations-payment').where("id", "==", order_id).stream()
        for doc in docs:
            receipt = doc.to_dict()['receipt']
            db.collection(u'registrations-payment').document(receipt).set({'payment_id': payment_id, 'signature': signature, 'status':'paid'}, merge=True)

        gen_events(receipt)

        return mail_services(order_id=order_id, receipt=receipt, is_test=False)
        # return Response({'message': 'Payment successful', 'razorpay_order_id': order_id, 'razorpay_payment_id': payment_id,})
        # except Exception:
        #     return HttpResponseRedirect(f'{settings.FRONTEND_URL}/failure?order_id={order_id}')
    except Exception:
        return HttpResponseRedirect(f'{settings.FRONTEND_URL}/failure?order_id={order_id}')

def gen_events(receipt):
    # receipts = ["T23-1679004544-VH", "T23-1679071739-OT", "T23-1679140485-HG", "T23-1679143187-Oh", "T23-1679144329-Vc", "T23-1679144749-sF", "T23-1679154341-Pq", "T23-1679201836-EE", "T23-1679205476-rI", "T23-1679214918-cH", "T23-1679227806-Yq"]

    participant = db.collection(u'participants').document(receipt).get().to_dict()
    participant_dict = {
        "email": participant["email"],
        "college": participant["college"],
        "phone": participant["phone"],
        "name":participant["name"],
    }

    if "teammembers" in participant:
        participant_dict["teammembers"] = participant["teammembers"]

    for event in participant["events"]:
        db.collection(u'eventwise-registrations').document(event).collection("registrations").document(receipt).set(participant_dict)

    # print(participant)

    return

@api_view(['GET'])
def dataman(request):
    return Response({'name': 'tiara_23_backend', 'from' : 'pk'})

@api_view(['GET', 'POST'])
def event_input(request):
    if request.method != 'POST':
        # return Response({'message': 'Event added successfully'})
        return render(request, 'event_input.html')
    data = request.POST.dict()
    event_type = data['event-type']
    name = data['name']
    data.pop('event-type')
    data.pop('submit')
    data['cord_names'] = data['cord_names'].split(',')
    data['cord_numbers'] = data['cord_numbers'].split(',')
    data['guidelines'] = data['guidelines'].split('\r\n')
    db.collection(event_type).document(name).set(data)
    # tech_events_ref.set(data)
    return Response({'message': 'Event added successfully'})


@api_view(['GET'])
def technical_data(request):
    event_ref = db.collection(u'technical-events')
    docs = event_ref.stream()
    tech_events = [doc.to_dict() for doc in docs]
    return Response(tech_events)

@api_view(['GET'])
def cultural_data(request):
    event_ref = db.collection(u'cultural-events')
    docs = event_ref.stream()
    cultural_events = [doc.to_dict() for doc in docs]
    return Response(cultural_events)

@api_view(['GET'])
def non_technical_data(request):
    event_ref = db.collection(u'non-technical-events')
    docs = event_ref.stream()
    non_tech_events = [doc.to_dict() for doc in docs]
    return Response(non_tech_events)

@api_view(['GET'])
def mega_data(request):
    event_ref = db.collection(u'mega-events')
    docs = event_ref.stream()
    mega_events = [doc.to_dict() for doc in docs]
    return Response(mega_events)

@api_view(['GET'])
def show_solo_events(request):
    solo_events = db.collection(u'event-booking').document('events').get().to_dict()['solo']
    return Response(solo_events)

@api_view(['GET'])
def show_bot_events(request):
    team_events = db.collection(u'event-booking').document('bots').get().to_dict()
    return Response(team_events.values())
    
@api_view(['GET'])
def core_team(request):
    docs = db.collection(u'coreTeam').stream()
    core_team = [doc.to_dict() for doc in docs]
    return Response(core_team)

@api_view(['GET'])
def test_mail_services(request):
    # return mail_services(order_id="order_LU3PjPaNAfeQ49" , payment_id="pay_LU3QDjUwniAiEj", receipt="T23-1679375446-Hi" , is_test=False)
    return mail_services(receipt="T23-1679714763-UT" , is_test=False)

def mail_services(**kwargs):
    receipt = kwargs["receipt"]
    # order_id = kwargs["order_id"]
    is_test = kwargs["is_test"]

    registration = db.collection(u'registrations-payment').document(receipt).get().to_dict()
    participant = db.collection(u'participants').document(receipt).get().to_dict()
    amount = registration["amount"] // 100
    events = participant["events"]
    email = participant["email"]
    name = participant["name"]

    if is_test:
        # to = ["19cs105.oren@sjec.ac.in"]
        to = ["19cs119.pravin@sjec.ac.in"]
    else:
        to = [email]

    if 'teammembers' in participant:
        team_members = participant["teammembers"]
        team_members_emails = [f"{member['email']}" for member in team_members]
        team_members_names = [f"{member['name']}" for member in team_members]
        to.extend(team_members_emails)
        html_message = render_to_string(
            'email.html', 
            {
                'name': name,
                'receipt_id': receipt,
                'amount': amount,
                'events': events,
                'team_members': team_members_names
            }
        )
        qrcode = generate_qr(f"""
            name: {name},
            transaction_id: {receipt},
            amount: {amount},
            events: {events},
            team_members: {team_members_names}
        """)
    else:
        #Generate html email content
        html_message = render_to_string(
            'email.html', 
            {
                'name': name,
                'receipt_id': receipt,
                'amount': amount,
                'events': events
            }
        )
        qrcode = generate_qr(f"""
                name: {name},
                transaction_id: {receipt},
                amount: {amount},
                events: {events}
                """)


    subject = "Tiara 2023 Registration"
    from_email = settings.EMAIL_HOST_USER
    plain_message = "You have successfully registered for Tiara 2023"


    registration_email = EmailMultiAlternatives(subject, plain_message, from_email, to, headers={'From' : 'Tiara SJEC'})



    registration_email.attach_alternative(html_message, "text/html")


    inmem_qr = io.BytesIO()
    qrcode.save(inmem_qr)
    registration_email.attach(receipt + '.png', inmem_qr.getbuffer(), 'image/png')

    try:
        pool = ThreadPool(processes=1)
        # async_result = pool.apply_async(send_mail(subject, plain_message, from_email, to, html_message=html_message))
        async_result = pool.apply_async(registration_email.send())
        # return HttpResponseRedirect(f'{settings.FRONTEND_URL}/success?order_id={order_id}&receipt_id={receipt}')
        return
    except Exception as e:
        print(e)
        return HttpResponseRedirect(f'{settings.FRONTEND_URL}/404.html')

    return HttpResponse('Success! Thank you for your message.')


@api_view(['GET'])
def schedule(request):
    events_23 = []
    events_24 = []
    events_25 = []
    for collection in ['technical-events','non-technical-events', 'cultural-events', 'mega-events']:
        docs = db.collection(collection).stream()
        for doc in docs:
            event = doc.to_dict()
            if event['date'] == '23-03-2023':
                events_23.append({"image_link":event['image-link'], "name":event['name'], "time":event['time'], "venue":event['venue'], "date":event['date']})
            elif event['date'] == '24-03-2023':
                events_24.append({"image_link":event['image-link'], "name":event['name'], "time":event['time'], "venue":event['venue'], "date":event['date']})
            elif event['date'] == '25-03-2023':
                events_25.append({"image_link":event['image-link'], "name":event['name'], "time":event['time'], "venue":event['venue'], "date":event['date']})
            else:
                dates = event['date'].split(',')
                for date in dates:
                    if date == '23-03-2023':
                        events_23.append({"image_link":event['image-link'], "name":event['name'], "time":event['time'], "venue":event['venue'], "date":date})
                    elif date == '24-03-2023':
                        events_24.append({"image_link":event['image-link'], "name":event['name'], "time":event['time'], "venue":event['venue'], "date":date})
                    elif date == '25-03-2023':
                        events_25.append({"image_link":event['image-link'], "name":event['name'], "time":event['time'], "venue":event['venue'], "date":date})
    # docs = db.collection(u'schedule').stream()
    # schedule = [doc.to_dict() for doc in docs]
    # return Response(schedule)
    return Response({'Day1': events_23, 'Day2': events_24, 'Day3': events_25})

def generate_qr(data):
    return qrcode.make(data)

# @api_view(['GET','POST'])
# def generate_ticket(request):
#     # from pyhtml2pdf import converter
#     import pdfkit
#     try:

#         module_dir = os.path.dirname(__file__)  # get current directory
#         file_path = os.path.join(module_dir, 'ticket.html')
#         html_content = open(file_path).read().format(
#             date='16/03/2023', 
#             time='10 AM',
#             name='Pragnya',
#             email='pragnya@gmail.com',
#             events='4 Standard, 1 Mega, 2 Bot',
#             order='Order #0123456789',
#             payment='Payment #0123456789'
#             )
#         print(html_content)
        
        # ticket = pdfkit.from_string(html_content, False) # use False as second argument to save pdf to a variable
        # print(type(ticket))
        # converter.convert(html_content, 'ticket.pdf') 
    #     return HttpResponse(html_content)
    # except Exception as ex:
    #     print(ex)

    # return HttpResponse('ticket generated')


# @api_view(['GET'])
# def generate_ticket():
#     pass
    

@api_view(['GET'])
def get_participants(request):
    receipts = db.collection(u'registrations-payment').where("status", "==", "paid").stream()
    # totalAmount = [doc.to_dict().get('amount')//100 for doc in receipts]
    receipts_list = []
    # allParticipants = {}
    totalAmount = 0
    for doc in receipts:
        receipts_list.append(doc.id)
        totalAmount += doc.to_dict().get('amount')//100

    # for receipt in receipts:
    # participants = db.collection(u'participants').document(receipt.id).get().to_dict()
    # amount = db.collection(u'registrations-payment').document(receipt.id).get().to_dict().get('amount')
    # totalAmount += amount//100
    # allParticipants[receipt.id] = participants | {'amount': amount//100}
    allParticipants = db.collection(u'participants').stream()
    allParticipants = {doc.id: doc.to_dict() for doc in allParticipants if doc.id in receipts_list}
    # totalAmount = sum([participant['amount'] for participant in allParticipants.values()])
    # print(allParticipants)

    return render(request, 'participants.html', {'participants': allParticipants, 'totalAmount': totalAmount})   


@api_view(['GET'])
def get_eventwise(request):
    event = request.GET.get('event')
    docs = db.collection(u'eventwise-registrations').document(event).collection("registrations").stream()
    participants = {doc.id: doc.to_dict() for doc in docs}
    emails = [participant['email'] for participant in participants.values()]
    # if download:
    #     pd.read_json(json.dumps(items)).to_excel('eventwise-registrations.xlsx')
    # return render(request, 'eventwiseParticipants.html', {'participants': participants, 'eventName': event})
    return Response({'emails': emails})

@api_view(['POST'])
def verify_participant(request):
    receipt_id = json.loads(request.body.decode('utf-8')).get('receipt_id')
    try:
        doc = db.collection(u'participants').document(receipt_id).get().to_dict()
        return Response({'status': 'success', 'name': doc.get('name'), 'email': doc.get('email')}, status=200)
    except Exception as e:
        print(e)
        return Response({'status': 'Id not found in Database'}, status=404)

@api_view(['GET', 'POST'])
def get_participants_events(request):
    if request.method != 'POST':
        return render(request, 'updateEvents.html')

    # receipt_id = json.loads(request.body.decode('utf-8')).get('receipt_id')
    receipt_id = request.POST.dict()['receipt_id']

    try:
        doc = db.collection(u'participants').document(receipt_id).get().to_dict()
        payment_details = db.collection(u'registrations-payment').document(receipt_id).get().to_dict()
        amount = payment_details.get('amount')//100
        status = payment_details.get('status')
        solo_events = db.collection(u'event-booking').document('events').get().to_dict()['solo']
        solo_events = ['']+solo_events

        name = doc.get('name')
        email = doc.get('email')
        events_registered = ",".join(doc.get('events'))
        no_of_events = list(range((amount//200)*4))
        return render(request, 'updateEvents.html', {'name': name, 'email': email, 'amount': amount, 'status': status, 'events_registered':events_registered, 'no_of_events': no_of_events, 'solo_events':solo_events, 'receipt_id': receipt_id})

    except Exception as e:
        print(e)
        return Response({'status': 'Id not found in Database'}, status=200)

@api_view(['POST'])
def update_participants_events(request):
    try:
        updated_events = request.POST.dict()
        receipt_id = updated_events.pop('receipt_id')
        updated_events = list(filter(None,(updated_events.values())))
        db.collection(u'participants').document(receipt_id).set({"events": updated_events}, merge=True)

        mail_services(receipt=receipt_id , is_test=False)
        gen_events(receipt_id)
    
        return render(request, 'updateSuccess.html')
    except Exception as e:
        return Response({'status': 'Could not update events into database, Try again by entering Receipt Id properly'}, status=200)

# @api_view(['POST'])
# def checkIn(request):
#     data = request.POST.dict()

#     return Response(data)


@api_view(['GET'])
def except_sjec(request):
    receipts = db.collection(u'registrations-payment').where("status", "==", "paid").stream()
    # totalAmount = [doc.to_dict().get('amount')//100 for doc in receipts]
    receipts_list = []
    # allParticipants = {}
    totalAmount = 0
    for doc in receipts:
        receipts_list.append(doc.id)
        # totalAmount += doc.to_dict().get('amount')//100

    # for receipt in receipts:
    # participants = db.collection(u'participants').document(receipt.id).get().to_dict()
    # amount = db.collection(u'registrations-payment').document(receipt.id).get().to_dict().get('amount')
    # totalAmount += amount//100
    # allParticipants[receipt.id] = participants | {'amount': amount//100}
    allParticipants = db.collection(u'participants').stream()
    allParticipants = {doc.id: doc.to_dict() for doc in allParticipants if doc.id in receipts_list and doc.to_dict().get('college') != 'St Joseph Engineering College, Vamanjoor'}
    # totalAmount = sum([participant['amount'] for participant in allParticipants.values()])
    # print(allParticipants)

    return render(request, 'participants.html', {'participants': allParticipants, 'totalAmount': totalAmount})