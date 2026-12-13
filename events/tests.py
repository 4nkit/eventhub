from rest_framework.test import APITestCase

from .models import Event


class EventHubFlowTests(APITestCase):
    def setUp(self):
        self.event = {"title": "PyCon India 2025", "venue": "NIMHANS Convention Centre, Bangalore",
                      "date": "2025-09-20", "total_seats": 3, "available_seats": 3, "status": "upcoming"}

    def test_full_flow(self):
        r = self.client.post('/api/events/', self.event, format='json')
        self.assertEqual(r.status_code, 201)
        eid = r.data['id']
        self.assertEqual(len(self.client.get('/api/events/').data), 1)
        self.assertEqual(len(self.client.get('/api/events/?status=completed').data), 0)
        self.assertEqual(len(self.client.get('/api/events/?venue=bangalore').data), 1)

        body = {"event": eid, "attendee_name": "Priya", "attendee_email": "p@example.com", "seats_reserved": 2}
        r = self.client.post('/api/reservations/', body, format='json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data['status'], 'confirmed')
        self.assertEqual(Event.objects.get(pk=eid).available_seats, 1)

        r2 = self.client.post('/api/reservations/', body, format='json')
        self.assertEqual(r2.status_code, 400)
        self.assertEqual(r2.data['non_field_errors'][0], 'Only 1 seat(s) available.')

        rid = r.data['id']
        c = self.client.post(f'/api/reservations/{rid}/cancel/')
        self.assertEqual(c.status_code, 200)
        self.assertEqual(c.data['status'], 'cancelled')
        self.assertEqual(Event.objects.get(pk=eid).available_seats, 3)
        self.assertEqual(self.client.post(f'/api/reservations/{rid}/cancel/').status_code, 400)
        self.assertEqual(len(self.client.get(f'/api/reservations/?event_id={eid}').data), 1)

    def test_validation(self):
        bad = dict(self.event, available_seats=10)
        self.assertEqual(self.client.post('/api/events/', bad, format='json').status_code, 400)
        done = dict(self.event, status='completed')
        eid = self.client.post('/api/events/', done, format='json').data['id']
        body = {"event": eid, "attendee_name": "A", "attendee_email": "a@b.com", "seats_reserved": 1}
        self.assertEqual(self.client.post('/api/reservations/', body, format='json').status_code, 400)
        eid2 = self.client.post('/api/events/', self.event, format='json').data['id']
        body.update(event=eid2, seats_reserved=0)
        self.assertEqual(self.client.post('/api/reservations/', body, format='json').status_code, 400)
        # PATCH must not crash
        self.assertEqual(self.client.patch(f'/api/events/{eid2}/', {"title": "X"}, format='json').status_code, 200)
