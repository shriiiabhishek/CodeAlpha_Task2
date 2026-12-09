from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from network.models import Follow
from posts.models import Comment, Like, Post
from network.models import Notification
from jobs.models import Application, AssessmentQuestion, Company, Job
from django.core.files.base import ContentFile
from django.conf import settings
from pathlib import Path
from profiles.resume_generator import build_profile_pdf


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

first_names = ['Aarav', 'Aditi', 'Aditya', 'Ananya', 'Arjun', 'Diya', 'Ishaan', 'Kavya', 'Meera', 'Nikhil', 'Priya', 'Rahul', 'Riya', 'Sana', 'Vihaan']
last_names = ['Kapoor', 'Joshi', 'Rao', 'Shah', 'Nair', 'Das', 'Menon', 'Bose', 'Iyer', 'Malhotra']
headlines = ['Software Developer | Django & APIs', 'Product Designer | Accessible Experiences', 'Data Analyst | Python & SQL', 'Computer Science Student | Open Source', 'Frontend Engineer | JavaScript & CSS']
locations = ['Bengaluru, India', 'Pune, India', 'Hyderabad, India', 'Chennai, India', 'Mumbai, India', 'Delhi, India']
skills = ['Python, Django, SQL, REST APIs', 'HTML, CSS, JavaScript, Accessibility', 'Python, Pandas, SQL, Data Visualization', 'Figma, UX Research, Prototyping, Design Systems', 'Java, Algorithms, Git, Testing']
degrees = ['B.Tech in Computer Science', 'B.Sc. in Information Technology', 'MCA', 'B.E. in Software Engineering']
schools = ['National Institute of Technology', 'University of Pune', 'Institute of Technology', 'State Technical University']

DEMO_USERS.extend([
    {
        'username': username,
        'email': f'{username}@example.test',
        'password': 'Demo@2026!',
        'full_name': name,
        'headline': headlines[index % len(headlines)],
        'location': locations[index % len(locations)],
        'about': f'{name} is a fictional early-career professional interested in {skills[index % len(skills)].lower()} and collaborative product work.',
        'education': f'{degrees[index % len(degrees)]}, {schools[index % len(schools)]} (2022–2026)',
        'skills': skills[index % len(skills)],
        'contact_info': '',
        'is_private': username == 'priya_private' or (username.startswith('demo_') and (index - 3) % 4 == 0),
        'avatar': '',
    }
    for index, (username, name) in enumerate([
        ('abhishek_demo', 'Abhishek Demo'), ('priya_private', 'Priya Private'), ('rahul_public', 'Rahul Public'),
    ] + [
        (f'demo_{first.lower()}_{last.lower()}', f'{first} {last}')
        for first, last in [(first, last) for first in first_names for last in last_names][:103]
    ])
])

DEMO_USERS.extend([
    {
        'username': username,
        'email': f'{username}@example.test',
        'password': 'Demo@2026!',
        'full_name': full_name,
        'headline': 'Early-career professional | Building a professional network',
        'location': 'India',
        'about': f'{full_name} is a fictional demo member for testing profiles, connections, and private messaging.',
        'education': '',
        'skills': 'Python, SQL, Communication',
        'contact_info': '',
        'avatar': '',
    }
    for username, full_name in [
        ('priya_nair', 'Priya Nair'),
        ('abhishek_shrivastava', 'Abhishek Shrivastava'),
        ('abhishek_nigam', 'Abhishek Nigam'),
        ('saurabh_kulshrestha', 'Saurabh Kulshrestha'),
        ('radha_bhatnagar', 'Radha Bhatnagar'),
    ]
])



class Command(BaseCommand):
    help = 'Seed idempotent sample accounts, profiles, posts, comments, likes, and follows for LinkedIn Lite.'

    def handle(self, *args, **options):
        with transaction.atomic():
            users_by_username = {}
            newly_created = 0

            for entry in DEMO_USERS:
                existing = User.objects.filter(username=entry['username']).first()
                if not existing:
                    existing = User.objects.filter(
                        profile__full_name__iexact=entry['full_name']
                    ).select_related('profile').first()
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
                profile.is_private = entry.get('is_private', False)
                if entry['avatar']:
                    profile.avatar = entry['avatar']
                profile.save()
                users_by_username[entry['username']] = user
                newly_created += 1

            if DEMO_USERS:
                aarav = users_by_username['aarav_sharma']
                maya = users_by_username['maya_lin']
                rohan = users_by_username['rohan_verma']
                elena = users_by_username['elena_rostova']

                post1_content = (
                    'Quick tip for final-year CS students preparing their portfolio: focus on one '
                    'complete, database-backed application with clean relational models, automated tests, '
                    'and clear documentation rather than ten half-finished landing pages.'
                )
                post2_content = (
                    'Refined our student developer workspace layout this morning. Keeping typography '
                    'crisp, spacing predictable, and interactive controls accessible makes a huge '
                    'difference in everyday usability.'
                )
                post3_content = (
                    'Just shipped relational constraints and AJAX interactions for LinkedIn Lite using '
                    'Django, DRF, and Vanilla JS. Zero unnecessary page reloads when liking posts, '
                    'posting comments, or connecting with peers!'
                )
                post4_content = (
                    'Looking to connect with fellow graduates and backend engineers exploring Python, '
                    'Django, and SQL query optimization. Happy to review code or swap interview prep notes.'
                )
                post1 = Post.objects.filter(author=elena, content=post1_content).first()
                if not post1:
                    post1 = Post.objects.create(author=elena, content=post1_content)
                post2 = Post.objects.filter(author=maya, content=post2_content).first()
                if not post2:
                    post2 = Post.objects.create(
                        author=maya, content=post2_content, image='posts/workspace_setup.jpg'
                    )
                post3 = Post.objects.filter(author=aarav, content=post3_content).first()
                if not post3:
                    post3 = Post.objects.create(author=aarav, content=post3_content)
                post4 = Post.objects.filter(author=rohan, content=post4_content).first()
                if not post4:
                    post4 = Post.objects.create(author=rohan, content=post4_content)

                for post, author, content in [
                    (post3, maya, 'Clean architecture, Aarav! The live comment and like updates feel super responsive.'),
                    (post3, elena, 'Great job enforcing unique constraints at the database layer too.'),
                    (post2, aarav, 'Love the minimalist desk setup and natural lighting!'),
                    (post1, rohan, 'Completely agree — walking through real schema design in interviews helps a lot.'),
                ]:
                    if not Comment.objects.filter(post=post, author=author, content=content).exists():
                        Comment.objects.create(post=post, author=author, content=content)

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
                    Like.objects.get_or_create(user=user, post=post)

                for follower, following in [
                    (aarav, maya),
                    (aarav, elena),
                    (maya, aarav),
                    (maya, elena),
                    (rohan, aarav),
                    (rohan, elena),
                    (elena, aarav),
                ]:
                    Follow.objects.get_or_create(follower=follower, following=following)
                notification_text = f'{aarav.username} sent you a connection request.'
                if not Notification.objects.filter(
                    recipient=maya,
                    actor=aarav,
                    kind='connection_request',
                    message=notification_text,
                ).exists():
                    Notification.objects.create(
                        recipient=maya,
                        actor=aarav,
                        kind='connection_request',
                        message=notification_text,
                    )

                recruiter = users_by_username['rahul_public']
                candidate = users_by_username['abhishek_demo']
                company, _ = Company.objects.get_or_create(owner=recruiter, name='Open Path Labs')
                job = Job.objects.filter(company=company, title='Python Developer Intern').first()
                if not job:
                    job = Job.objects.create(company=company, title='Python Developer Intern', **{
                        'category': 'Python Developer',
                        'description': 'A fictional internship focused on Django, APIs, and relational data.',
                        'eligibility': 'Students with Python fundamentals and a portfolio project.',
                        'required_skills': 'Python, Django, SQL', 'location': 'Remote', 'mode': 'remote',
                        'employment_type': 'internship', 'experience': 'Entry level',
                        'compensation': 'Fictional stipend: ₹15,000/month', 'vacancies': 2,
                        'is_demo': True,
                    })
                if not job.is_demo:
                    job.is_demo = True
                    job.save(update_fields=['is_demo'])
                Application.objects.get_or_create(job=job, applicant=candidate, defaults={
                    'status': 'assessment_pending',
                    'resume': ContentFile(b'%PDF-1.4 fictional demo resume', name='abhishek-demo-resume.pdf'),
                })
                sample_company, _ = Company.objects.get_or_create(
                    owner=recruiter,
                    name='LinkedIn Lite Demo Studio',
                    defaults={
                        'description': 'Fictional sample company for demonstrating the job portal. This company is not hiring.',
                    },
                )
                sample_jobs = [
                    {
                        'title': 'Demo Full Stack Engineer',
                        'category': 'Full Stack Engineer',
                        'required_skills': 'Python, Django, JavaScript, SQL',
                        'employment_type': 'full_time',
                        'experience': '0–2 years',
                        'compensation': 'Demo range: ₹6–9 LPA',
                    },
                    {
                        'title': 'Demo Python Developer',
                        'category': 'Python Developer',
                        'required_skills': 'Python, Django, REST APIs, SQLite',
                        'employment_type': 'full_time',
                        'experience': 'Entry level',
                        'compensation': 'Demo range: ₹5–8 LPA',
                    },
                    {
                        'title': 'Demo Java Developer Internship',
                        'category': 'Java Developer',
                        'required_skills': 'Java, OOP, Git, SQL',
                        'employment_type': 'internship',
                        'experience': 'Student or recent graduate',
                        'compensation': 'Demo stipend: ₹18,000/month',
                    },
                    {
                        'title': 'Demo SQL Developer',
                        'category': 'SQL Developer',
                        'required_skills': 'SQL, SQLite, PostgreSQL, data modeling',
                        'employment_type': 'full_time',
                        'experience': '0–2 years',
                        'compensation': 'Demo range: ₹5–8 LPA',
                    },
                ]
                for sample in sample_jobs:
                    Job.objects.get_or_create(
                        company=sample_company,
                        title=sample['title'],
                        defaults={
                            **sample,
                            'description': (
                                'Fictional sample listing for testing the LinkedIn Lite job portal. '
                                'This is not a real vacancy and the demo company is not hiring.'
                            ),
                            'eligibility': 'Demo requirements only; no real applications are being accepted.',
                            'location': 'India · Remote',
                            'mode': 'remote',
                            'vacancies': 1,
                            'is_demo': True,
                        },
                    )
                demo_questions = [
                    ('Which keyword defines a Python function?', ['func', 'def', 'function', 'lambda'], 1),
                    ('Which collection stores unique values?', ['list', 'tuple', 'set', 'dict'], 2),
                    ('Which Django component maps URLs to views?', ['URLconf', 'middleware', 'model', 'template'], 0),
                    ('Which HTML element is the main page heading?', ['<div>', '<h1>', '<span>', '<meta>'], 1),
                    ('Which CSS property changes text color?', ['font-color', 'text-style', 'color', 'foreground'], 2),
                    ('Which JavaScript method selects the first matching element?', ['querySelector', 'getElements', 'selectOne', 'findNode'], 0),
                    ('Which pandas object is two-dimensional?', ['Index', 'Series', 'DataFrame', 'Scalar'], 2),
                    ('What does supervised learning use?', ['Labeled examples', 'Only clusters', 'No data', 'Random labels'], 0),
                ]
                for prompt, choices, answer in demo_questions:
                    category = 'Python Developer'
                    if prompt.startswith(('Which HTML', 'Which CSS', 'Which JavaScript')):
                        category = 'Frontend Developer'
                    elif prompt.startswith(('Which pandas', 'What does supervised')):
                        category = 'Machine Learning Intern'
                    if not AssessmentQuestion.objects.filter(category=category, prompt=prompt).exists():
                        AssessmentQuestion.objects.create(
                            category=category,
                            prompt=prompt,
                            choices=choices,
                            correct_index=answer,
                        )

        generated_resumes = 0
        for user in users_by_username.values():
            if user.email.endswith(('@example.test', '@linkedinlite.dev')):
                path = Path(settings.MEDIA_ROOT) / 'demo-resumes' / f'{user.username}.pdf'
                if not path.exists():
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(build_profile_pdf(user.profile))
                    generated_resumes += 1
        if newly_created:
            self.stdout.write(self.style.SUCCESS(f'Seeded {newly_created} LinkedIn Lite demo members.'))
        else:
            self.stdout.write(self.style.NOTICE('All demo accounts already exist; existing accounts were preserved.'))
        self.stdout.write('Idempotent sample posts and job data were ensured.')
        self.stdout.write(f'Generated {generated_resumes} fictional demo resumes.')
        self.stdout.write(
            'New demo accounts use Demo@2026!; existing accounts and passwords are never reset.'
        )
