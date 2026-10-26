import {
  LayoutDashboard, User, FileText, Briefcase, ClipboardList, Layers, Trophy, Bell,
  ScanText, Target, TrendingUp, Compass, MessageSquare, Bot, Users, Building2,
  CheckCheck, History, BarChart3,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";

export interface NavItem {
  label: string;
  path: string;
  icon: LucideIcon;
}

export const studentNav: NavItem[] = [
  { label: "Dashboard", path: "/student", icon: LayoutDashboard },
  { label: "Profile", path: "/student/profile", icon: User },
  { label: "Resume", path: "/student/resume", icon: FileText },
  { label: "Placement Drives", path: "/student/drives", icon: Briefcase },
  { label: "My Applications", path: "/student/applications", icon: ClipboardList },
  { label: "Placement Rounds", path: "/student/rounds", icon: Layers },
  { label: "Results", path: "/student/results", icon: Trophy },
  { label: "Notifications", path: "/student/notifications", icon: Bell },
  { label: "AI Resume Analysis", path: "/student/ai/resume", icon: ScanText },
  { label: "Job Matching", path: "/student/ai/matching", icon: Target },
  { label: "Skill Gap", path: "/student/ai/skill-gap", icon: TrendingUp },
  { label: "Career Recommendations", path: "/student/ai/careers", icon: Compass },
  { label: "Interview Preparation", path: "/student/ai/interview", icon: MessageSquare },
  { label: "AI Assistant", path: "/student/ai/assistant", icon: Bot },
];

export const adminNav: NavItem[] = [
  { label: "Dashboard", path: "/admin", icon: LayoutDashboard },
  { label: "Students", path: "/admin/students", icon: Users },
  { label: "Companies", path: "/admin/companies", icon: Building2 },
  { label: "Placement Drives", path: "/admin/drives", icon: Briefcase },
  { label: "Applications", path: "/admin/applications", icon: ClipboardList },
  { label: "Shortlisting", path: "/admin/shortlisting", icon: CheckCheck },
  { label: "Placement Rounds", path: "/admin/rounds", icon: Layers },
  { label: "Results", path: "/admin/results", icon: Trophy },
  { label: "Notifications", path: "/admin/notifications", icon: Bell },
  { label: "Placement History", path: "/admin/history", icon: History },
  { label: "Analytics", path: "/admin/analytics", icon: BarChart3 },
];
