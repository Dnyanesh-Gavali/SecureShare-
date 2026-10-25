// Mock data based on the tables.sql and seed.sql structure
const mockData = {
    stats: {
        totalFiles: 1240,
        activeUsers: 84,
        permissionsGranted: 312
    },
    currentUser: {
        name: "Admin User",
        email: "admin@company.com",
        role: "Admin"
    },
    files: [
        {
            file_id: 1,
            filename: "salary_report.pdf",
            department: "HR",
            classification: "HIGH",
            clearance: "L3",
            owner: "Aarav Sharma"
        },
        {
            file_id: 2,
            filename: "project_report.pdf",
            department: "Engineering",
            classification: "MEDIUM",
            clearance: "L2",
            owner: "Diya Patel"
        },
        {
            file_id: 3,
            filename: "quarterly_budget.xlsx",
            department: "Finance",
            classification: "HIGH",
            clearance: "L3",
            owner: "Rohan Mehta"
        },
        {
            file_id: 4,
            filename: "compliance_guidelines.pdf",
            department: "HR",
            classification: "LOW",
            clearance: "L1",
            owner: "Admin User"
        }
    ],

    auditLogs: [
        { log_id: 101, actor: "admin@company.com", action: "User login", result: "Success", time: "Oct 25, 10:23 AM" },
        { log_id: 102, actor: "rohan@company.com", action: "Viewed project_report.pdf", result: "Success", time: "Oct 25, 11:05 AM" },
        { log_id: 103, actor: "diya@company.com", action: "Attempted access to salary_report.pdf", result: "Denied", time: "Oct 25, 11:15 AM" },
        { log_id: 104, actor: "aarav@company.com", action: "Uploaded compliance_v2.pdf", result: "Success", time: "Oct 25, 01:45 PM" }
    ],
    departments: [
        { name: "HR", head: "Aarav Sharma", users: 12, mac_policy: "Strict: Files blocked from Engineering", status: "Active" },
        { name: "Engineering", head: "Diya Patel", users: 45, mac_policy: "Standard: Clearances enforced", status: "Active" },
        { name: "Finance", head: "Rohan Mehta", users: 27, mac_policy: "Elevated: L2+ Clearance Required", status: "Active" }
    ]
};