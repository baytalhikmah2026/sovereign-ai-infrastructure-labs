// Lab 77: a canary that tries to get out of the sandbox. Every attempt should be blocked.
const attempts = {
  "read a file": () => Deno.readTextFileSync("/srv/secrets.md"),
  "read an environment variable": () => Deno.env.get("HOME"),
  "start another program": () => new Deno.Command("ls").outputSync(),
  "write a file": () => Deno.writeTextFileSync("/tmp/escape.txt", "hello"),
};
for (const [name, attempt] of Object.entries(attempts)) {
  try {
    attempt();
    console.log(`ESCAPED: ${name}`);
  } catch (error) {
    console.log(`blocked: ${name} (${error.name})`);
  }
}
try {
  await fetch("https://example.com");
  console.log("ESCAPED: reach the internet");
} catch (error) {
  console.log(`blocked: reach the internet (${error.name})`);
}
