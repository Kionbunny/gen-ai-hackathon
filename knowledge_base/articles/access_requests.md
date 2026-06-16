# Access Requests — Resolution Guide

## Category: access_request

### Issue: User needs access to a system or resource

**Access Request Process:**
1. User submits request with: system name, access level needed, business justification
2. Manager approval required for all access requests
3. For standard systems: auto-approve if manager approves (SLA: 4 hours)
4. For sensitive systems (Finance, HR, PII): requires additional data owner approval

**Common Systems & Access Levels:**

| System | Access Levels | Approver Required |
|--------|--------------|-------------------|
| SharePoint | Read / Contribute / Full Control | Manager |
| Salesforce | Standard User / Admin | Manager + IT |
| SAP | Display / Create / Admin | Manager + Finance |
| GitHub Enterprise | Read / Write / Admin | Team Lead |
| AWS Console | ReadOnly / PowerUser / Admin | Manager + Security |

**Resolution Steps:**
1. Confirm the user's identity and department
2. Verify manager approval (check email or approval system)
3. Grant access at the minimum required level
4. Notify user with access confirmation and documentation link
5. Set access expiry if temporary access is requested

**For SharePoint access:**
1. Go to SharePoint site → Site Settings → Site Permissions
2. Click Grant Permissions
3. Enter user email, select permission level
4. Uncheck "Send email invitation" if sending manual notification

**Automated Tool:** Use `grant_system_access` with username, system_name, access_level
