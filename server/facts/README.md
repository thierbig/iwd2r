# The server for facts

It takes in what players agreed to share ([docs/telemetry.md](../../docs/telemetry.md)) and shows the totals on a page behind a password. It is one script, `worker.js`, that runs at Cloudflare as a "Worker", and one table, `schema.sql`, in Cloudflare's database "D1". The free plan is enough: it takes 100,000 texts a day, and a player sends one a day at most. Above that Cloudflare refuses until the next day (midnight UTC).

Until all steps are done nothing is asked and nothing is sent: a launcher built without the address doesn't have the question at all.

## Setting it up

About half an hour, once. You need a browser and a terminal (on Windows: PowerShell).

1. **Make a Cloudflare account** at <https://dash.cloudflare.com/sign-up>, with an e-mail address and a password, and confirm the e-mail. Choose the free plan where it asks. You don't need to add a website or a domain. Turn on two-step login under "My Profile", "Authentication".

2. **Install Node.js** from <https://nodejs.org> (the LTS version). Then check it in a new terminal:

   ```
   node -v
   ```

   It has to say v22.19 or higher. An older one stops the next steps with an error.

3. **Go into this folder** of your copy of the repository. All commands below are typed here.

   ```
   cd server/facts
   ```

4. **Log in.** This opens the browser; press "Allow" there. `npx` fetches Cloudflare's tool "wrangler" the first time; answer `y`.

   ```
   npx wrangler login
   ```

5. **Make the database.**

   ```
   npx wrangler d1 create iwd2r-facts
   ```

   If it asks whether it should add the database to the configuration for you, say **no**. It prints a line like `"database_id": "1a2b3c4d-..."`. Open `wrangler.toml` and put that id in the place of the one there, which is our own. The id isn't a secret and can be committed.

6. **Make the table in it.** Answer `y` if it asks.

   ```
   npx wrangler d1 execute iwd2r-facts --remote --file=schema.sql
   ```

7. **Put the script online.**

   ```
   npx wrangler deploy
   ```

   The first time it asks for a name for your address, `<name>.workers.dev`. **Every player can see this name** in the launcher's program, so take one like `iwd2r`, not your own name or e-mail. (If it doesn't ask, the account has a name already. It can be changed in the dashboard under "Workers & Pages", "Your subdomain", "Change"; do that before you go on.)

   At the end it prints the address, for example `https://iwd2r-facts.iwd2r.workers.dev`. Write it down.

8. **Set the password** for the page with the totals. Take a long one, from a password manager. It asks for it; what you type stays invisible.

   ```
   npx wrangler secret put READ_PASSWORD
   ```

   Without this step the page doesn't exist (404). The password is only at Cloudflare; never write it into a file here.

9. **Try it.** Open the address in the browser. It asks for a name and a password: any name, and the password from step 8. You should see "What iwd2r is played with" and "nothing yet" below each title. In the first minute after step 7 an error is normal.

   Then send a text of your own. PowerShell:

   ```
   $text = '{"format":1,"number":"00000000000000000000000000000000","iwd2r":"0.1.0","system":"windows","games":["original"],"hd_pack":[],"mods":[],"other_mods":0,"newest_saves":[]}'
   (Invoke-WebRequest -UseBasicParsing -Method Post -Body $text https://iwd2r-facts.iwd2r.workers.dev/facts).StatusCode
   ```

   Linux and macOS:

   ```
   curl -i -d '{"format":1,"number":"00000000000000000000000000000000","iwd2r":"0.1.0","system":"linux","games":["original"],"hd_pack":[],"mods":[],"other_mods":0,"newest_saves":[]}' https://iwd2r-facts.iwd2r.workers.dev/facts
   ```

   The answer is 204, and the page in the browser shows one player after you reload it. Take the test away again:

   ```
   npx wrangler d1 execute iwd2r-facts --remote --command "DELETE FROM facts WHERE number = '00000000000000000000000000000000'"
   ```

10. **Give the launcher the address**, with `/facts` at the end. In `.github/workflows/release.yml`, at the step "Configure":

    ```
    run: cmake --preset ${{ matrix.preset }} -DIWD2R_LAUNCHER=ON -DIWD2R_FACTS_URL=https://iwd2r-facts.iwd2r.workers.dev/facts
    ```

    That way only released launchers ask and send, and builds people make themselves don't. The next release has the question. Before that release, `docs/telemetry.md` has to be on `main`, because "More about it" in the launcher opens it there.

## Later

**The totals:** the address in the browser. They count each player of the last 30 days once.

**Delete a player's rows.** He sends his number, which Settings shows him:

```
npx wrangler d1 execute iwd2r-facts --remote --command "DELETE FROM facts WHERE number = 'THE-NUMBER'"
```

Cloudflare keeps a history for undoing mistakes in the database ("Time Travel"), on the free plan for 7 days. After that the rows are gone there too.

**Delete old rows**, now and then:

```
npx wrangler d1 execute iwd2r-facts --remote --command "DELETE FROM facts WHERE day < date('now', '-365 days')"
```

**Switch it off:** in the dashboard under "Workers & Pages", "iwd2r-facts", "Settings", or with `npx wrangler delete`. The launchers out there don't mind: a failure is silent, and they try again the next day. Then take the address out of `release.yml`.

**Change something:** edit `worker.js`, run the tests, then `npx wrangler deploy` again. A new field has to be added in `launcher/core/facts.cpp`, in its tests, here and in `docs/telemetry.md`; put the server online before the launcher, since it refuses fields it doesn't know.

**Tests:** `bun test` in this folder ([bun](https://bun.sh)). To run the script on your own computer, without an account: `npx wrangler d1 execute iwd2r-facts --local --file=schema.sql`, then `npx wrangler dev`.

## What it does and doesn't keep

- One row per random number and day: the number, the day, the text. A second text on the same day takes the first one's place.
- A text over 32 KB is refused, and so is one with a field it doesn't know, a missing field or a value out of its range.
- It doesn't read, store or log the address a text comes from. Cloudflare sees it, as with every website. Its logs would keep it, and they are on by default for new Workers, so `wrangler.toml` turns them off (`[observability]`). **Leave that as it is**, in the dashboard too.
- Anybody can send made-up texts in the right format. The totals are a hint, not proof.
