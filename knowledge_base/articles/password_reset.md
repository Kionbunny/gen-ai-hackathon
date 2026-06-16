# Password Reset & Account Lockout — Resolution Guide

## Category: password_reset

### Issue: User cannot log in — password expired or forgotten

**Resolution Steps:**
1. Verify user identity via employee ID or manager confirmation
2. Navigate to Active Directory Users and Computers (ADUC)
3. Locate the user account in the appropriate OU
4. Right-click → Reset Password
5. Set a temporary password following the policy: min 12 chars, uppercase, number, special char
6. Check "User must change password at next logon"
7. Send temporary password via secure channel (SMS or manager)
8. Confirm user can log in with temporary password
9. Close ticket after user sets new password

**Self-Service Option:**
- Direct users to: https://selfservice.company.com/password-reset
- Users need their employee ID + registered mobile number

**Common Errors:**
- "Password does not meet requirements" → Ensure policy: 12+ chars, 1 uppercase, 1 number, 1 special char
- "Account disabled" → Account needs to be re-enabled first, requires manager approval

---

### Issue: Account Locked Out

**Symptoms:** "Your account has been locked" error on Windows login or VPN

**Resolution Steps:**
1. Confirm account is locked in AD (badPwdCount will be ≥ threshold)
2. Unlock the account: ADUC → Account → Unlock Account
3. Ask user if they know their password — if yes, just unlock; if no, also reset
4. Check if lockout is recurring (may indicate malware or sync issue on mobile device)
5. If recurring lockout: remove corporate account from mobile devices, re-add after unlock

**Automated Tool:** Use `unlock_ad_account` tool with the username
