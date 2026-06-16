# Software Installation — Resolution Guide

## Category: software_install

### Issue: Need to install approved software

**Approved Software Catalog:**
The following software can be auto-deployed without additional approval:
- Microsoft Office 365 (Word, Excel, PowerPoint, Teams)
- Zoom / Webex
- Adobe Acrobat Reader
- 7-Zip / WinRAR
- Google Chrome / Firefox
- Slack
- Visual Studio Code
- Notepad++

**Resolution Steps:**
1. Verify the software is in the approved catalog
2. Confirm the user's machine name from their ticket or AD profile
3. Use Software Center: Start → Microsoft Endpoint Manager → Software Center
4. Search for the software and click Install
5. If not available in Software Center, submit deployment via ITSM tool

**Using Self-Service Software Center:**
1. Open Software Center (search in Start menu)
2. Go to "Applications" tab
3. Find the required software
4. Click Install — estimated time: 10-15 minutes
5. Reboot may be required

---

### Issue: Software installation failing

**Common Errors:**
- "Insufficient permissions" → User needs local admin rights (submit access request)
- "Disk space insufficient" → Free up space: delete temp files, run Disk Cleanup
- "Package corrupted" → Re-download from official source, clear SCCM cache
- Error 1603 (MSI): Run as Administrator, check event viewer for details

**SCCM Cache Clear:**
1. Open Control Panel → Configuration Manager → Cache Tab
2. Delete files older than 30 days
3. Retry installation

**Automated Tool:** Use `install_software_package` with package_name and machine_name
