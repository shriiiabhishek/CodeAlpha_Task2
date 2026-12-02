from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from network.models import Follow
from posts.models import Comment, Like, Post


DEMO_USERS = [
    {
        'username': 'aarav_sharma',
        'email': 'aarav@linkedinlite.dev',
        'password': 'DemoUser@2026',
        'full_name': 'Aarav Sharma',
        'headline': 'Computer Science Final Year | Python & Django Developer',
        'location': 'Bengaluru, India',
        'about': (
            'Final-year Computer Science student passionate about building clean backend architectures, '
            'RESTful APIs, and scalable database-backed web applications with Python and Django.'
        ),
        'education': 'B.Tech in Computer Science & Engineering, IIIT Bengaluru (2022 - 2026)',
        'skills': 'Python, Django, Django REST Framework, SQLite, PostgreSQL, HTML5, CSS3, JavaScript',
        'contact_info': 'aarav@linkedinlite.dev | github.com/aarav-sharma',
        'avatar': 'avatars/aarav.jpg',
    },
    {
        'username': 'maya_lin',
        'email': 'maya@linkedinlite.dev',
        'password': 'DemoUser@2026',
        'full_name': 'Maya Lin',
        'headline': 'Product Designer & Frontend Engineer | Design Systems',
        'location': 'Seattle, WA',
        'about': (
            'Bridging human-centered UX research and clean frontend engineering. Previously interned on '
            'accessibility tooling and developer productivity portals.'
        ),
        'education': 'B.S. in Human-Computer Interaction, University of Washington (2021 - 2025)',
        'skills': 'UI/UX Design, HTML5, CSS3, Vanilla JavaScript, Accessibility, Prototyping, Figma',
        'contact_info': 'maya@linkedinlite.dev | mayalin.design',
        'avatar': 'avatars/maya.jpg',
    },
    {
        'username': 'rohan_verma',
        'email': 'rohan@linkedinlite.dev',
        'password': 'DemoUser@2026',
        'full_name': 'Rohan Verma',
        'headline': 'Junior Full-Stack Engineer | Open Source Contributor',
        'location': 'Pune, India',
        'about': (
            'Fresh graduate focusing on web performance, relational database modeling, and automated '
            'testing suites. Actively seeking entry-level software engineering roles.'
        ),
        'education': 'B.E. in Information Technology, COEP Pune (2021 - 2025)',
        'skills': 'Python, Django, JavaScript, SQL, Git, Linux, REST APIs, Unit Testing',
        'contact_info': 'rohan@linkedinlite.dev',
        'avatar': 'avatars/rohan.jpg',
    },
    {
        'username': 'elena_rostova',
        'email': 'elena@linkedinlite.dev',
        'password': 'DemoUser@2026',
        'full_name': 'Elena Rostova',
        'headline': 'Backend & Cloud Infrastructure Engineer | Mentor for Grads',
        'location': 'Austin, TX',
        'about': (
            'Building reliable distributed APIs and mentoring computer science students preparing for '
            'technical interviews and portfolio projects.'
        ),
        'education': 'M.S. in Computer Science, UT Austin (2019 - 2021)',
        'skills': 'Python, Django, System Design, Docker, SQLite, API Security, Mentoring',
        'contact_info': 'elena@linkedinlite.dev',
        'avatar': 'avatars/elena.jpg',
    },
    {
        'username': 'ananya_iyer',
        'email': 'ananya@linkedinlite.dev',
        'password': 'DemoUser@2026',
        'full_name': 'Ananya Iyer',
        'headline': 'Data Analyst & Python Developer | SQL & Visualization',
        'location': 'Chennai, India',
        'about': 'Turning messy datasets into clear product decisions using Python, SQL, and statistical modeling.',
        'education': 'B.Tech in Data Science, SRM Institute (2021 - 2025)',
        'skills': 'Python, SQL, Pandas, Data Visualization, Statistics, SQLite',
        'contact_info': 'ananya@linkedinlite.dev',
        'avatar': '',
    },
    {
        'username': 'kabir_mehta',
        'email': 'kabir@linkedinlite.dev',
        'password': 'DemoUser@2026',
        'full_name': 'Kabir Mehta',
        'headline': 'DevOps & Linux Enthusiast | Docker & CI/CD Pipelines',
        'location': 'Mumbai, India',
        'about': 'Automating deployments, container workflows, and observability pipelines for student and startup teams.',
        'education': 'B.E. in Computer Engineering, VJTI Mumbai (2022 - 2026)',
        'skills': 'Linux, Docker, GitHub Actions, Python, Bash, Networking',
        'contact_info': 'kabir@linkedinlite.dev',
        'avatar': '',
    },
    {
        'username': 'sneha_kulkarni',
        'email': 'sneha@linkedinlite.dev',
        'password': 'DemoUser@2026',
        'full_name': 'Sneha Kulkarni',
        'headline': 'Frontend Web Developer | Semantic HTML5, CSS3 & Vanilla JS',
        'location': 'Pune, India',
        'about': 'Passionate about accessible interfaces, responsive grids, and zero-bloat web applications.',
        'education': 'MCA, Savitribai Phule Pune University (2023 - 2025)',
        'skills': 'HTML5, CSS3, JavaScript, Accessibility, Responsive Design, Git',
        'contact_info': 'sneha@linkedinlite.dev',
        'avatar': '',
    },
    {
        'username': 'dev_patel',
        'email': 'dev@linkedinlite.dev',
        'password': 'DemoUser@2026',
        'full_name': 'Dev Patel',
        'headline': 'Backend Engineering Intern | Django & REST APIs',
        'location': 'Ahmedabad, India',
        'about': 'Building clean database schemas, authentication flows, and automated test coverage in Django.',
        'education': 'B.Tech in ICT, DA-IICT Gandhinagar (2022 - 2026)',
        'skills': 'Python, Django, Django REST Framework, PostgreSQL, Redis, API Design',
        'contact_info': 'dev@linkedinlite.dev',
        'avatar': '',
    },
    {
        'username': 'sophia_chen',
        'email': 'sophia@linkedinlite.dev',
        'password': 'DemoUser@2026',
        'full_name': 'Sophia Chen',
        'headline': 'Machine Learning Grad Student | NLP & Applied AI',
        'location': 'San Jose, CA',
        'about': 'Researching retrieval-augmented generation and practical NLP evaluation pipelines.',
        'education': 'M.S. in Artificial Intelligence, San Jose State University (2024 - 2026)',
        'skills': 'Python, PyTorch, NLP, FastAPI, SQL, Machine Learning',
        'contact_info': 'sophia@linkedinlite.dev',
        'avatar': '',
    },
    {
        'username': 'vikram_singh',
        'email': 'vikram@linkedinlite.dev',
        'password': 'DemoUser@2026',
        'full_name': 'Vikram Singh',
        'headline': 'Cybersecurity Analyst & Backend Developer | AppSec',
        'location': 'New Delhi, India',
        'about': 'Focused on secure authentication, OWASP Top 10 hardening, and safe web API architecture.',
        'education': 'B.Tech in Information Security, NSUT Delhi (2021 - 2025)',
        'skills': 'Application Security, Python, Django, OWASP, Linux, Network Security',
        'contact_info': 'vikram@linkedinlite.dev',
        'avatar': '',
    },
    {
        'username': 'meera_nair',
        'email': 'meera@linkedinlite.dev',
        'password': 'DemoUser@2026',
        'full_name': 'Meera Nair',
        'headline': 'QA Automation Engineer | Pytest & Playwright Testing',
        'location': 'Kochi, India',
        'about': 'Writing reliable end-to-end browser tests and API regression suites for fast-moving engineering teams.',
        'education': 'B.Tech in Computer Science, CUSAT Kochi (2021 - 2025)',
        'skills': 'Playwright, Pytest, Python, JavaScript, CI/CD, API Testing',
        'contact_info': 'meera@linkedinlite.dev',
        'avatar': '',
    },
    {
        'username': 'lucas_silva',
        'email': 'lucas@linkedinlite.dev',
        'password': 'DemoUser@2026',
        'full_name': 'Lucas Silva',
        'headline': 'Mobile & Web Product Engineer | Cross-Platform Apps',
        'location': 'Toronto, Canada',
        'about': 'Shipping clean, user-friendly consumer products and developer utilities.',
        'education': 'B.Sc. in Computer Science, University of Toronto (2020 - 2024)',
        'skills': 'JavaScript, HTML5, CSS3, REST APIs, Python, Product Engineering',
        'contact_info': 'lucas@linkedinlite.dev',
        'avatar': '',
    },
    {
        'username': 'isha_gupta',
        'email': 'isha@linkedinlite.dev',
        'password': 'DemoUser@2026',
        'full_name': 'Isha Gupta',
        'headline': 'Technical Writer & Developer Advocate | Docs & Tutorials',
        'location': 'Noida, India',
        'about': 'Helping developers learn backend frameworks through clear guides, code samples, and workshops.',
        'education': 'B.Tech in Computer Science, JIIT Noida (2021 - 2025)',
        'skills': 'Technical Writing, Python, Django, Git, Markdown, Developer Relations',
        'contact_info': 'isha@linkedinlite.dev',
        'avatar': '',
    },
    {
        'username': 'arjun_reddy',
        'email': 'arjun@linkedinlite.dev',
        'password': 'DemoUser@2026',
        'full_name': 'Arjun Reddy',
        'headline': 'Software Engineer (Fresher) | Algorithms & System Design',
        'location': 'Hyderabad, India',
        'about': 'Solving algorithmic challenges and building full-stack portfolio projects for software engineering roles.',
        'education': 'B.Tech in CSE, IIIT Hyderabad (2022 - 2026)',
        'skills': 'Python, C++, Django, SQLite, Data Structures, Algorithms',
        'contact_info': 'arjun@linkedinlite.dev',
        'avatar': '',
    },
]


class Command(BaseCommand):
    help = 'Seed idempotent sample accounts, profiles, posts, comments, likes, and follows for LinkedIn Lite.'

    def handle(self, *args, **options):
        with transaction.atomic():
            had_users_before = User.objects.exists()
            users_by_username = {}
            newly_created = 0

            for entry in DEMO_USERS:
                existing = User.objects.filter(username=entry['username']).first()
                if existing:
                    users_by_username[entry['username']] = existing
                    continue

                parts = entry['full_name'].split(None, 1)
                user = User.objects.create_user(
                    username=entry['username'],
                    email=entry['email'],
                    password=entry['password'],
                    first_name=parts[0],
                    last_name=parts[1] if len(parts) > 1 else '',
                )
                profile = user.profile
                profile.full_name = entry['full_name']
                profile.headline = entry['headline']
                profile.location = entry['location']
                profile.about = entry['about']
                profile.education = entry['education']
                profile.skills = entry['skills']
                profile.contact_info = entry['contact_info']
                if entry['avatar']:
                    profile.avatar = entry['avatar']
                profile.save()
                users_by_username[entry['username']] = user
                newly_created += 1

            if not had_users_before:
                aarav = users_by_username['aarav_sharma']
                maya = users_by_username['maya_lin']
                rohan = users_by_username['rohan_verma']
                elena = users_by_username['elena_rostova']

                post1 = Post.objects.create(
                    author=elena,
                    content=(
                        'Quick tip for final-year CS students preparing their portfolio: focus on one '
                        'complete, database-backed application with clean relational models, automated tests, '
                        'and clear documentation rather than ten half-finished landing pages.'
                    ),
                )
                post2 = Post.objects.create(
                    author=maya,
                    content=(
                        'Refined our student developer workspace layout this morning. Keeping typography '
                        'crisp, spacing predictable, and interactive controls accessible makes a huge '
                        'difference in everyday usability.'
                    ),
                    image='posts/workspace_setup.jpg',
                )
                post3 = Post.objects.create(
                    author=aarav,
                    content=(
                        'Just shipped relational constraints and AJAX interactions for LinkedIn Lite using '
                        'Django, DRF, and Vanilla JS. Zero unnecessary page reloads when liking posts, '
                        'posting comments, or connecting with peers!'
                    ),
                )
                post4 = Post.objects.create(
                    author=rohan,
                    content=(
                        'Looking to connect with fellow graduates and backend engineers exploring Python, '
                        'Django, and SQL query optimization. Happy to review code or swap interview prep notes.'
                    ),
                )

                Comment.objects.create(
                    post=post3,
                    author=maya,
                    content='Clean architecture, Aarav! The live comment and like updates feel super responsive.',
                )
                Comment.objects.create(
                    post=post3,
                    author=elena,
                    content='Great job enforcing unique constraints at the database layer too.',
                )
                Comment.objects.create(
                    post=post2,
                    author=aarav,
                    content='Love the minimalist desk setup and natural lighting!',
                )
                Comment.objects.create(
                    post=post1,
                    author=rohan,
                    content='Completely agree — walking through real schema design in interviews helps a lot.',
                )

                for user, post in [
                    (aarav, post1),
                    (maya, post1),
                    (rohan, post1),
                    (aarav, post2),
                    (elena, post2),
                    (maya, post3),
                    (rohan, post3),
                    (elena, post3),
                    (aarav, post4),
                ]:
                    Like.objects.create(user=user, post=post)

                for follower, following in [
                    (aarav, maya),
                    (aarav, elena),
                    (maya, aarav),
                    (maya, elena),
                    (rohan, aarav),
                    (rohan, elena),
                    (elena, aarav),
                ]:
                    Follow.objects.create(follower=follower, following=following)

        if newly_created:
            self.stdout.write(self.style.SUCCESS(f'Seeded {newly_created} LinkedIn Lite demo members.'))
        else:
            self.stdout.write(self.style.NOTICE('All demo members already exist; skipping seed.'))
