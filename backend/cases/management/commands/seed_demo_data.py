from datetime import date, time

from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import Role, User
from cases.models import Case, CaseHistory
from courtrooms.models import Courtroom
from hearings.models import Hearing
from parties.models import Party

DEMO_PASSWORD = 'password'


class Command(BaseCommand):
    help = 'Seeds roles, demo users, courtrooms, parties, cases and hearings for Gasabo Primary Court.'

    @transaction.atomic
    def handle(self, *args, **options):
        roles = {name: Role.objects.get_or_create(name=name)[0] for name, _ in Role.NAME_CHOICES}

        def user(email, full_name, phone, role_name):
            obj, created = User.objects.get_or_create(
                email=email, defaults={'full_name': full_name, 'phone': phone, 'role': roles[role_name]}
            )
            if created:
                obj.set_password(DEMO_PASSWORD)
                obj.save()
            return obj

        admin = user('admin@gasabo.gov.rw', 'Aline Mukamana', '+250 788 100 101', Role.ADMINISTRATOR)
        registrar = user('registrar@gasabo.gov.rw', 'Jean Claude Niyonsenga', '+250 788 100 202', Role.REGISTRAR)
        judge_a = user('judge@gasabo.gov.rw', 'Judge A. Mukamana', '+250 788 100 303', Role.JUDGE)
        advocate = user('advocate@gasabo.gov.rw', 'Eric Habimana', '+250 788 100 404', Role.ADVOCATE)
        judge_j = user('judge.habimana@gasabo.gov.rw', 'Judge J. Habimana', '+250 788 100 305', Role.JUDGE)
        judge_c = user('judge.uwase@gasabo.gov.rw', 'Judge C. Uwase', '+250 788 100 306', Role.JUDGE)
        if admin.is_superuser is False:
            admin.is_staff = True
            admin.is_superuser = True
            admin.save(update_fields=['is_staff', 'is_superuser'])

        rooms = {}
        for name, location, capacity, status in [
            ('Courtroom 1', 'Ground floor', 40, Courtroom.AVAILABLE),
            ('Courtroom 2', 'First floor', 30, Courtroom.AVAILABLE),
            ('Courtroom 3', 'First floor', 25, Courtroom.OCCUPIED),
        ]:
            rooms[name], _ = Courtroom.objects.get_or_create(
                name=name, defaults={'location': location, 'capacity': capacity, 'status': status}
            )

        parties = {}
        for letter, party_type in zip('ABCDEFGHIJ', [
            'Individual', 'Company', 'Individual', 'Organisation', 'Individual',
            'Individual', 'Company', 'Individual', 'Individual', 'Organisation',
        ]):
            name = f'Party {letter}'
            parties[name], _ = Party.objects.get_or_create(
                full_name=name, defaults={'party_type': party_type, 'address': 'Gasabo District'}
            )

        def make_case(number, case_type, title, description, filed, status, judge, party_a, party_b):
            case, created = Case.objects.get_or_create(
                case_number=number,
                defaults={
                    'case_type': case_type, 'title': title, 'description': description,
                    'filing_date': filed, 'status': status, 'assigned_judge': judge, 'created_by': registrar,
                },
            )
            if created:
                case.participants.set([parties[party_a], parties[party_b]])
                CaseHistory.objects.create(
                    case=case, user=registrar, action='Case registered',
                    description=f'{case.case_number} was registered by the court registry.',
                )
                if judge:
                    CaseHistory.objects.create(
                        case=case, user=registrar, action='Judge assigned',
                        description=f'{judge.full_name} was assigned to this matter.',
                    )
            return case

        case1 = make_case(
            'RC 00123/2026', 'Civil', 'Land dispute',
            'A civil claim concerning a land boundary in Gasabo.',
            date(2026, 9, 3), Case.IN_HEARING, judge_a, 'Party A', 'Party B',
        )
        case2 = make_case(
            'RC 00131/2026', 'Civil', 'Debt recovery',
            'A claim for recovery of an outstanding debt.',
            date(2026, 9, 21), Case.REGISTERED, None, 'Party C', 'Party D',
        )
        case3 = make_case(
            'RC 00098/2026', 'Family', 'Family matter', 'A family court matter.',
            date(2026, 8, 11), Case.ADJOURNED, judge_j, 'Party E', 'Party F',
        )
        case4 = make_case(
            'RC 00077/2026', 'Commercial', 'Contract dispute',
            'A dispute arising from a commercial contract.',
            date(2026, 7, 29), Case.DECIDED, judge_a, 'Party G', 'Party H',
        )
        case5 = make_case(
            'RC 00110/2026', 'Civil', 'Property damage',
            'A claim relating to property damage.',
            date(2026, 9, 2), Case.IN_HEARING, judge_c, 'Party I', 'Party J',
        )

        def make_hearing(case, judge, room, hearing_date, hearing_time, status, notes=''):
            Hearing.objects.get_or_create(
                case=case, hearing_date=hearing_date, hearing_time=hearing_time,
                defaults={
                    'judge': judge, 'courtroom': room, 'status': status,
                    'notes': notes, 'created_by': registrar,
                },
            )

        make_hearing(case1, judge_a, rooms['Courtroom 1'], date(2026, 11, 12), time(9, 0), Hearing.SCHEDULED)
        make_hearing(case3, judge_j, rooms['Courtroom 1'], date(2026, 11, 13), time(9, 30), Hearing.ADJOURNED, 'Matter adjourned.')
        make_hearing(case5, judge_c, rooms['Courtroom 3'], date(2026, 11, 14), time(10, 0), Hearing.SCHEDULED)
        make_hearing(case2, judge_a, rooms['Courtroom 2'], date(2026, 11, 12), time(11, 0), Hearing.SCHEDULED)
        make_hearing(case4, judge_a, rooms['Courtroom 2'], date(2026, 11, 18), time(10, 0), Hearing.COMPLETED, 'Judgment delivered.')

        self.stdout.write(self.style.SUCCESS(
            'Seed complete. Demo logins (password: password): '
            'admin@gasabo.gov.rw, registrar@gasabo.gov.rw, judge@gasabo.gov.rw, advocate@gasabo.gov.rw'
        ))
