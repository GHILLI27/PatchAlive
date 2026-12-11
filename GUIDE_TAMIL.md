# PatchAlive - படிப்படியாக

ஒவ்வொரு படியும் முடிந்த பிறகே அடுத்ததுக்குப் போங்கள்.

## படி 1: zip-ஐ D drive-இல் பிரிப்பது (PowerShell)
    Expand-Archive -Path "$env:USERPROFILE\Downloads\PatchAlive.zip" -DestinationPath D:\ -Force

## படி 2: Contract deploy
1. studio.genlayer.com திறங்கள்.
2. D:\PatchAlive\contract\patch_alive.py file-ஐ upload செய்யுங்கள்.
3. Deploy அழுத்துங்கள் (எதுவும் type செய்யத் தேவையில்லை).
4. வரும் contract address-ஐ copy செய்து வைத்துக்கொள்ளுங்கள்.

## படி 3: Studio சோதனை 1 (Pixel 8)
check_device-இல்:
- brand: google
- model: Pixel 8
- url: https://support.google.com/pixelphone/answer/4457705?hl=en

Transaction முடிந்ததும் get_check-இல் 0 கொடுங்கள். எதிர்பார்ப்பது: "status": "SUPPORTED"

## படி 4: Studio சோதனை 2 (Pixel 5)
அதே url, model: Pixel 5. பிறகு get_check-இல் 1. எதிர்பார்ப்பது: "status": "ENDED"

## படி 5: Studio சோதனை 3 (இல்லாத மாடல்)
அதே url, model: Pixel 99. பிறகு get_check-இல் 2. எதிர்பார்ப்பது: "status": "UNKNOWN"

## படி 6: Website-இல் address போடுவது (PowerShell)
0xADDRESS என்ற இடத்தில் உங்கள் address போடுங்கள்.

    Set-Content D:\PatchAlive\patchalive-site\config.js 'window.PATCHALIVE_CONTRACT = "0xADDRESS";'

## படி 7: Website deploy (PowerShell)
    cd D:\PatchAlive\patchalive-site; vercel --prod --yes

வரும் vercel.app link-ஐத் திறந்து, "Pixel 8" button, பிறகு "Check updates" அழுத்திப் பாருங்கள்.

## படி 8: GitHub (GHILLI27)
GHILLI27 account-இல் github.com/new திறந்து PatchAlive என்ற காலியான public repo உருவாக்குங்கள். பிறகு:

    cd D:\PatchAlive; git init; git add .; git commit -m "PatchAlive"; git branch -M main; git remote add origin https://github.com/GHILLI27/PatchAlive.git; git push -u origin main

## படி 9: Portal submit
Project form-இல் GitHub link, website link, contract address கொடுக்கவும். விளக்கம்:

PatchAlive tells you if a used phone or router still gets security updates. You give the model and the maker's official support page. GenLayer validators read it, agree on supported, ended or unknown, and save the exact sentence they used. Only official hosts are accepted, the exact model must be named, and code checks any end date.
