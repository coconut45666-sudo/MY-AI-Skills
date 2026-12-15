# Choose a publishing route

Start with the user's existing project and accounts. Identify the actual output format, audience, lifetime, storage and possible charges. Base the decision on visible tools and host settings. The agent that builds the site and the service that hosts it can be different.

## Match the request

| Request | Suitable route | Stop or adapt when |
| --- | --- | --- |
| “Send my friends a portfolio.” | A built-in page publisher or a static host that serves the chosen assets. | The URL only works in the owner's session, or the publisher drops linked images. |
| “Let my team review this privately.” | A restricted site or shared artifact with the required audience controls. | The only available route is public. |
| “Let people upload and see each other's files.” | A backend or native app service with shared storage and separate read/write controls. | The app only uses browser storage or a static file server. |
| “Give me a demo for today's meeting.” | A hosted preview when its lifetime and access match the meeting. | The address is local or requires permission the audience lacks. |
| “Update this live app.” | The same approved site, with a verified data migration and recovery plan. | The target, backup, data location or release status is uncertain. |

## Examples to look for

These examples describe different hosting models. Use an option only if it is available and appropriate in this session. The skill never installs a provider or signs up on the user's behalf.

- **[ChatGPT Sites](https://help.openai.com/en/articles/20001339-creating-and-using-chatgpt-sites)** — use its native site format. Review the private preview, included material and audience controls. Deploying a site can give the owner a URL before others have access. Check the sharing settings separately.
- **[Claude Artifacts](https://support.claude.com/en/articles/9547008-share-artifacts)** — for a supported self-contained experience, use the artifact's sharing controls. Confirm the viewer's sign-in and organization requirements. A shared artifact does not imply that an arbitrary server process is running.
- **[GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)** — for an approved static site, inspect the existing publishing source or deployment workflow. Check project-relative URLs under the actual site path. Do not send Node server code, runtime data or private project files to a static host.
- **[Replit Publishing](https://docs.replit.com/learn/projects-and-artifacts/replit-deployments)** — match the publishing type to the app and review access and billing choices. Keep persistent uploads in a suitable storage service. Check the published address independently of the development preview.
- **Other integrations** — check the connected host's supported runtime, project identity, preview versus production settings, build directory and access controls. Use its documented publisher. Do not assume that a repository push is authorized or that it creates a website.

## No matching publisher

If the agent can run local commands, prepare a clean [website package](publish-adaptations.md) and test it locally. Give the user the website files and name the missing capability. If the agent can only return text, provide self-contained HTML for a simple static page when feasible and explain what still needs a host. Never send a chat transcript, an editor link, a file path or a private preview as a public website.

## Verify the link

Use a session with the intended visitor's permissions. Follow the URL to its final page. Check the site's actual content and a real asset. For a restricted site, confirm that an anonymous visitor cannot access protected files. Report any unsupported check, known expiry or dependency on a running session. Keep private links out of public logs.
