# Email Issues — Resolution Guide

## Category: email_issue

### Issue: Not receiving emails

**Resolution Steps:**
1. Check if user can send emails (send a test to themselves)
2. Check Junk/Spam folder — emails may be filtered
3. Verify mailbox storage: Settings → Storage (should be < 95%)
4. Check inbox rules that may be moving emails: Settings → Rules
5. Check if email address is on any block/quarantine list

**If emails are in quarantine:**
1. Check Exchange Admin Center → Protection → Quarantine
2. Release legitimate emails to user's inbox
3. Whitelist sender if needed

---

### Issue: Cannot send emails / Getting bounce-backs

**Common Bounce-Back Codes:**
- 550 5.1.1: Recipient doesn't exist → verify email address
- 421 4.7.0: IP blocked → contact network team
- 552 5.2.2: Recipient mailbox full → recipient needs to free space
- 530 5.7.0: Authentication required → re-enter email password in client

**Outlook Configuration:**
- Server: mail.company.com
- Port (IMAP): 993 (SSL) 
- Port (SMTP): 587 (TLS)
- Use Windows credentials: Yes

**Automated Tool:** Use `check_email_queue` to verify service status
