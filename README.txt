Setup (one time)
1. Create a new GitHub repo (public is fine: it contains only the EPG, no keys). Upload everything in this folder
   (keep the .github folder and docs/.nojekyll).
2. Repo -> Settings -> Secrets and variables -> Actions -> New repository secret:
   EPG_URL      = (the provider EPG .gz link - do NOT write it in any file)
   PLAYLIST_URL = (your provider SS-IPTV playlist link - do NOT write it in any file)
3. Repo -> Settings -> Pages -> Source: "Deploy from a branch", Branch: main, Folder: /docs.
4. Repo -> Actions -> "Update EPG" -> Run workflow. Runs automatically every 6 hours afterwards.
5. The EPG link will be: https://<your-user>.github.io/<repo>/epg.xml
6. Take the SS-IPTV playlist from the provider, set its first line to:
   #EXTM3U x-tvg-url="https://<your-user>.github.io/<repo>/epg.xml" catchup-type="shift"
   host it in a SECRET gist (it contains your stream tokens) and add the gist's Raw link in ss-iptv.com.
