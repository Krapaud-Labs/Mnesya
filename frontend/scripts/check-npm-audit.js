const { spawnSync } = require('node:child_process');

const audit = spawnSync('npm', ['audit', '--audit-level=high', '--json'], {
    encoding: 'utf8',
});

if (audit.error || !audit.stdout) {
    console.error('Unable to run npm audit.');
    if (audit.error) console.error(audit.error.message);
    if (audit.stderr) console.error(audit.stderr);
    process.exit(1);
}

let report;
try {
    report = JSON.parse(audit.stdout);
} catch (error) {
    console.error('Unable to parse npm audit output.');
    console.error(error.message);
    console.error(audit.stderr);
    process.exit(1);
}

const vulnerabilities = Object.entries(report.vulnerabilities || {}).filter(
    ([, vulnerability]) =>
        vulnerability.severity === 'high' || vulnerability.severity === 'critical'
);

const allowedExpoZodChain = {
    zod: (vulnerability) =>
        !vulnerability.isDirect &&
        JSON.stringify(vulnerability.nodes) ===
            JSON.stringify(['node_modules/@expo/cli/node_modules/zod']) &&
        vulnerability.via.length === 1 &&
        vulnerability.via[0].url ===
            'https://github.com/advisories/GHSA-mrhx-c7xc-m3w5',
    '@expo/cli': (vulnerability) =>
        JSON.stringify(vulnerability.nodes) ===
            JSON.stringify(['node_modules/@expo/cli']) &&
        JSON.stringify(vulnerability.via) === JSON.stringify(['zod']) &&
        JSON.stringify(vulnerability.effects) === JSON.stringify(['expo']),
    expo: (vulnerability) =>
        JSON.stringify(vulnerability.nodes) === JSON.stringify(['node_modules/expo']) &&
        JSON.stringify(vulnerability.via) ===
            JSON.stringify(['@expo/cli', '@expo/fingerprint']),
};

const unapproved = vulnerabilities.filter(([name, vulnerability]) => {
    const exception = allowedExpoZodChain[name];
    return !exception || !exception(vulnerability);
});

if (unapproved.length > 0) {
    console.error('High or critical npm vulnerabilities require review:');
    for (const [name, vulnerability] of unapproved) {
        console.error(`- ${name}: ${vulnerability.severity}`);
    }
    console.error(audit.stdout);
    process.exit(1);
}

const acceptedCount = vulnerabilities.length;
if (acceptedCount > 0) {
    console.warn(
        'Accepted one documented upstream exception: GHSA-mrhx-c7xc-m3w5 in the pinned Expo CLI Zod 3 dependency chain. All other high and critical findings remain blocking.'
    );
}

console.log('npm audit passed for all non-excepted high and critical findings.');
