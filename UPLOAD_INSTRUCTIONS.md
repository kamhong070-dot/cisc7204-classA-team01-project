# How to create the public video URL

## Option A — GitHub Releases (recommended)

1. Create a **public** GitHub repository, or open your existing repository.
2. In the right sidebar, click **Releases** → **Draft a new release**.
3. Set a tag such as `demo-v1` and a release title such as `Technical Demo`.
4. In the **Attach binaries** area, drag in `technical_demo.mp4`.
   You may also attach `cisc7204-Class_A-Team_01-FinalProjectArchive.zip`.
5. Click **Publish release**.
6. Right-click the attached `technical_demo.mp4` → **Copy link address**.
7. The link will look like:
   ```text
   https://github.com/USERNAME/REPOSITORY/releases/download/demo-v1/technical_demo.mp4
   ```

## Option B — Push to the repository and use a raw link

```bash
git clone https://github.com/USERNAME/REPOSITORY.git
cd REPOSITORY
cp "/path/to/technical_demo.mp4" .
git add technical_demo.mp4 cisc7204-Class_A-Team_01-FinalProjectArchive.zip
git commit -m "Add technical demo and sanitized project archive"
git push
```

Then open `technical_demo.mp4` in GitHub, click **Raw**, and copy the URL:

```text
https://raw.githubusercontent.com/USERNAME/REPOSITORY/main/technical_demo.mp4
```

## After uploading

1. Paste the real link into `URL_FOR_SUBMISSION.md`.
2. Send the link to the assistant to have it inserted into:
   - the PPT closing slide (`Part C — link to upload`), and
   - the Word script generated from the PPT.

## Reminder

- Keep the repository **public**.
- Do not upload anything from `../private_backup/`.
- The video is 03:19, so it satisfies the "maximum 5 minutes" requirement.
