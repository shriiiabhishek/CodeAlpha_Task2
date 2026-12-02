import { spawn, spawnSync } from 'child_process';

function runStep(args: string[]): void {
  const result = spawnSync('python3', args, { stdio: 'inherit' });
  if (result.status !== 0) {
    process.exit(result.status ?? 1);
  }
}

runStep(['manage.py', 'migrate', '--noinput']);
runStep(['manage.py', 'seed_demo']);

const django = spawn('python3', ['-u', 'manage.py', 'runserver', '0.0.0.0:3000', '--noreload'], {
  stdio: 'inherit',
});

const shutdown = (signal: NodeJS.Signals) => {
  if (!django.killed) {
    django.kill(signal);
  }
};

process.on('SIGINT', () => shutdown('SIGINT'));
process.on('SIGTERM', () => shutdown('SIGTERM'));

django.on('exit', (code) => {
  process.exit(code ?? 0);
});
