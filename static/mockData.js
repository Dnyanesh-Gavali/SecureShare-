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
        { filename: "salary_report.pdf", department: "HR", classification: "HIGH", clearance: "L3", owner: "Aarav Sharma" },
        { filename: "project_report.pdf", department: "Engineering", classification: "MEDIUM", clearance: "L2", owner: "Diya Patel" },
        { filename: "quarterly_budget.xlsx", department: "Finance", classification: "HIGH", clearance: "L3", owner: "Rohan Mehta" },
        { filename: "compliance_guidelines.pdf", department: "HR", classification: "LOW", clearance: "L1", owner: "Admin User" }
    ]
};