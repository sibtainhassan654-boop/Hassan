// npm run voice -- <command>: manage the narrator voice.
import {spawnSync} from 'node:child_process';
import {existsSync, mkdirSync, readdirSync} from 'node:fs';
import {join, resolve} from 'node:path';
import {Command} from 'commander';
import {chatterboxSpeak, describePlan, detectHardware, planFor} from './content/chatterbox';
import {activeVoice, createProfile, loadProfile, referenceFile, setActiveVoice} from './content/voices';

const program = new Command().name('voice').description('Clone, choose and test the narrator voice (local, free)');

program.command('setup').description('install Chatterbox into .cache/venv-cb').action(() => {
  const venv = join(process.cwd(), '.cache', 'venv-cb');
  const run = (c: string, a: string[]) => {
    if (spawnSync(c, a, {stdio: 'inherit'}).status !== 0) throw new Error(`${c} ${a.join(' ')} failed`);
  };
  if (!existsSync(join(venv, 'bin', 'python'))) run(process.env.PYTHON ?? 'python3', ['-m', 'venv', venv]);
  run(join(venv, 'bin', 'pip'), ['install', '-q', 'chatterbox-tts', 'setuptools<81']);
  const h = detectHardware();
  console.log(`✓ ${describePlan(h, planFor(h))}`);
});

program.command('hardware').description('show detected hardware and the chosen settings').action(() => {
  const h = detectHardware();
  console.log(describePlan(h, planFor(h)));
});

program
  .command('clone <file>')
  .description('create a voice from an audio or video file')
  .requiredOption('--name <name>', 'name for this voice')
  .requiredOption('--authorized <statement>', 'whose voice it is and that they agreed, e.g. "My own voice"')
  .option('--start <seconds>', 'use the recording from this second (default: best part is found automatically)', Number)
  .option('--length <seconds>', 'seconds to use, 6–30', Number)
  .option('--use', 'also make it the narrator for all videos')
  .action((file, o) => {
    const {profile, warnings} = createProfile({name: o.name, file: resolve(file), authorization: o.authorized, start: o.start, length: o.length});
    console.log(`✓ voice "${profile.name}" from ${profile.segment.start.toFixed(1)} s, ${profile.segment.length.toFixed(1)} s long`);
    for (const w of warnings) console.warn(`  ⚠ ${w}`);
    if (o.use) setActiveVoice(profile.name);
    console.log(o.use ? '✓ now the narrator for all videos' : `Listen first: npm run voice -- sample ${profile.name}   then: npm run voice -- use ${profile.name}`);
  });

program
  .command('sample <name>')
  .description('speak a test line with a cloned voice')
  .option('--text <text>', 'line to speak', "Only have one day in Nuremberg? Follow this route. We start at Nuremberg's main railway station.")
  .action(async (name, o) => {
    if (!loadProfile(name)) throw new Error(`No cloned voice "${name}".`);
    const h = detectHardware();
    const plan = planFor(h);
    console.log(describePlan(h, plan));
    mkdirSync(join(process.cwd(), 'out'), {recursive: true});
    const file = join(process.cwd(), 'out', `sample-${name}.wav`);
    await chatterboxSpeak([{text: o.text, file}], referenceFile(name), plan);
    console.log(`✓ ${file}`);
  });

program.command('use <name>').description('make a voice the narrator for all future videos').action((name) => {
  setActiveVoice(name);
  console.log(`✓ narrator: ${name}`);
});

program.command('list').description('show the narrator and cloned voices').action(() => {
  console.log(`narrator: ${activeVoice()}`);
  const dir = join(process.cwd(), 'voices');
  for (const d of existsSync(dir) ? readdirSync(dir) : []) if (loadProfile(d)) console.log(`cloned:   ${d} (${loadProfile(d)!.authorization})`);
});

program.parseAsync().catch((e) => {
  console.error(`✖ ${e instanceof Error ? e.message : e}`);
  process.exit(1);
});
