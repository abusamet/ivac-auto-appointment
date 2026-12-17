# SPDX-License-Identifier: MIT
"""Peak-time session survival guide (English + Bangla).

At slot-release time thousands of applicants hit the IVAC server at
once; pages hang and the booking session/token is easily lost to a
refresh, a duplicate tab/login, a dropped connection, or a missed
slot-hold/payment deadline. This guide is the legitimate playbook:
protect the one session you have, in the one tab you have. It never
suggests token copying, server pinging, simulated activity, or
multi-tab farming.
"""

from __future__ import annotations

ENGLISH = """\
# Session Guard — peak-time session survival checklist

Why sessions die at peak time: the server is overloaded, pages hang,
and the token is invalidated by a refresh, a second tab/login, a
network drop, or a missed slot-hold/payment deadline. Protect the
one session you have:

## Before the window opens
- [ ] Use ONE tab only, in one browser, on one device. Close every
      other IVAC tab — duplicate sessions can invalidate the token.
- [ ] Stable connection: wired or strong Wi-Fi if possible, phone
      hotspot charged as backup. Avoid switching networks mid-booking.
- [ ] Webfile PDF ready (original, under 30 days), payment method
      ready (card / bKash / Nagad / Bangla QR, BDT 1,500), centre and
      date preferences decided — the booking session is short.
- [ ] Turn on Session Guard in the extension popup: refresh warning,
      autosave, single-tab warning, tab-discard protection.
- [ ] Plug the laptop in; disable sleep/screensaver for the window.

## During booking
- [ ] Do NOT refresh. Do NOT press Back. Do NOT open a second tab
      "just to check" — that is how tokens get lost.
- [ ] Start the Session Guard timer when the slot is held and again
      at payment; alerts fire at 5 / 2 / 1 minutes.
- [ ] If the page hangs: wait. A slow page is usually the server
      queueing, not a dead session. Give it minutes, not seconds.
- [ ] If entries vanish after a reload/crash: use Session Guard
      "Restore saved entries", then review every field by hand.

## If payment hangs or the connection drops
- [ ] Do NOT refresh during payment and do NOT pay a second time
      blindly — a double payment is worse than a slow one.
- [ ] Wait for the connection, then use the portal's payment-status
      check / your invoice download to see whether it went through.
- [ ] Keep screenshots of any success/failure message and the
      transaction reference from your bank/MFS app.

## What Session Guard does not do
It never copies or reuses tokens, never pings the server to fake
activity, never simulates clicks/keystrokes, and never farms tabs.
If the server itself drops your session, no tool can resurrect it —
log in again in the same single tab and re-enter the queue fairly.
"""

BANGLA = """\
# সেশন গার্ড — পিক টাইমে সেশন বাঁচানোর চেকলিস্ট

পিক টাইমে সেশন কেন হারায়: সার্ভারে হাজার হাজার মানুষ একসঙ্গে
ট্রাই করে, পেজ হ্যাং করে, আর রিফ্রেশ, দ্বিতীয় ট্যাব/লগইন, নেট
ড্রপ বা স্লট-হোল্ড/পেমেন্ট ডেডলাইন মিস হলেই টোকেন ইনভ্যালিড হয়ে
যায়। আপনার একটাই সেশন, সেটাকেই রক্ষা করুন:

## উইন্ডো খোলার আগে
- [ ] একটাই ট্যাব, একটাই ব্রাউজার, একটাই ডিভাইস ব্যবহার করুন।
      বাকি সব IVAC ট্যাব বন্ধ করুন — ডুপ্লিকেট সেশনে টোকেন
      হারাতে পারে।
- [ ] স্থির কানেকশন: সম্ভব হলে ওয়্যার্ড/শক্তিশালী Wi-Fi, ব্যাকআপ
      হিসেবে ফোন হটস্পট রেডি রাখুন। বুকিংয়ের মাঝে নেটওয়ার্ক
      বদলাবেন না।
- [ ] ওয়েবফাইল PDF রেডি (অরিজিনাল, ৩০ দিনের কম পুরনো), পেমেন্ট
      মাধ্যম রেডি (কার্ড / বিকাশ / নগদ / বাংলা QR, ১,৫০০ টাকা),
      সেন্টার ও তারিখের পছন্দ ঠিক করা — বুকিং সেশন খুব ছোট।
- [ ] এক্সটেনশন পপআপে Session Guard চালু করুন: রিফ্রেশ ওয়ার্নিং,
      অটোসেভ, সিঙ্গেল-ট্যাব ওয়ার্নিং, ট্যাব-ডিসকার্ড প্রোটেকশন।
- [ ] ল্যাপটপ চার্জে লাগান; উইন্ডোর সময় স্লিপ/স্ক্রিনসেভার বন্ধ
      রাখুন।

## বুকিংয়ের সময়
- [ ] রিফ্রেশ করবেন না। Back চাপবেন না। "শুধু দেখার জন্য" দ্বিতীয়
      ট্যাব খুলবেন না — এভাবেই টোকেন হারায়।
- [ ] স্লট হোল্ড হলে এবং পেমেন্টের সময় Session Guard টাইমার চালু
      করুন; ৫ / ২ / ১ মিনিটে অ্যালার্ট আসবে।
- [ ] পেজ হ্যাং করলে: অপেক্ষা করুন। ধীর পেজ মানে সাধারণত সার্ভার
      কিউতে আছে, সেশন মরে যায়নি। সেকেন্ড নয়, মিনিট ধরে অপেক্ষা
      করুন।
- [ ] রিলোড/ক্র্যাশের পর এন্ট্রি হারালে: Session Guard-এর
      "Restore saved entries" ব্যবহার করুন, তারপর প্রতিটি ফিল্ড
      নিজে যাচাই করুন।

## পেমেন্ট হ্যাং করলে বা নেট চলে গেলে
- [ ] পেমেন্টের সময় রিফ্রেশ করবেন না এবং না বুঝে দ্বিতীয়বার
      পেমেন্ট করবেন না — ডাবল পেমেন্ট ধীর পেমেন্টের চেয়ে খারাপ।
- [ ] কানেকশন ফেরার অপেক্ষা করুন, তারপর পোর্টালের পেমেন্ট-স্ট্যাটাস
      চেক / ইনভয়েস ডাউনলোড দিয়ে দেখুন পেমেন্ট হয়েছে কিনা।
- [ ] সাকসেস/ফেইল মেসেজের স্ক্রিনশট এবং ব্যাংক/MFS অ্যাপের
      ট্রানজ্যাকশন রেফারেন্স রেখে দিন।

## Session Guard যা করে না
এটা কখনো টোকেন কপি/রিইউজ করে না, সার্ভারকে পিং করে ভুয়া
অ্যাক্টিভিটি দেখায় না, ক্লিক/কিস্ট্রোক সিমুলেট করে না, ট্যাব
ফার্মিংও করে না। সার্ভার নিজেই সেশন ফেলে দিলে কোনো টুলই সেটা
ফেরাতে পারবে না — একই একটা ট্যাবে আবার লগইন করে ন্যায্যভাবে
কিউতে ঢুকুন।
"""


def session_guide_text(lang: str = "both") -> str:
    """Return the checklist in English, Bangla, or both (default)."""
    if lang == "en":
        return ENGLISH
    if lang == "bn":
        return BANGLA
    if lang == "both":
        return ENGLISH + "\n---\n\n" + BANGLA
    raise ValueError(f"unknown lang {lang!r}; use en, bn or both")
