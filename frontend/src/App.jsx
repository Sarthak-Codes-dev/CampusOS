import {
  LayoutDashboard,
  CalendarCheck,
  CalendarDays,
  ClipboardList,
  GraduationCap,
  BookOpen,
  Settings,
  Bell,
} from "lucide-react";

const menuItems = [
  { name: "Dashboard", icon: LayoutDashboard },
  { name: "Attendance", icon: CalendarCheck },
  { name: "Timetable", icon: CalendarDays },
  { name: "Assignments", icon: ClipboardList },
  { name: "Academics", icon: GraduationCap },
  { name: "Study Planner", icon: BookOpen },
  { name: "Settings", icon: Settings },
];

const subjects = [
  { name: "Data Structures", attendance: 82 },
  { name: "Database Management", attendance: 74 },
  { name: "Java Programming", attendance: 88 },
  { name: "Computer Architecture", attendance: 68 },
  { name: "Mathematics", attendance: 81 },
];

function App() {
  return (
    <div className="min-h-screen bg-slate-950 text-white md:flex">

      {/* Sidebar */}
      <aside className="w-full border-b border-slate-800 bg-slate-900 p-6 md:min-h-screen md:w-64 md:border-b-0 md:border-r">
        <h1 className="mb-10 text-2xl font-bold">
          Campus<span className="text-indigo-400">OS</span>
        </h1>

        <nav className="space-y-2">
          {menuItems.map((item) => {
            const Icon = item.icon;

            return (
              <div
                key={item.name}
                className={`flex items-center gap-3 rounded-lg p-3 ${
                  item.name === "Dashboard"
                    ? "bg-indigo-600"
                    : "text-slate-400 hover:bg-slate-800"
                }`}
              >
                <Icon size={20} />
                <span>{item.name}</span>
              </div>
            );
          })}
        </nav>
      </aside>

      {/* Main dashboard */}
      <main className="flex-1 p-6 md:p-10">

        <header className="mb-10 flex items-center justify-between">
          <div>
            <h2 className="text-3xl font-bold">Dashboard</h2>
            <p className="mt-2 text-slate-400">
              Welcome to your academic workspace.
            </p>
          </div>
          <Bell className="text-slate-400" />
        </header>

        {/* Stats */}
        <section className="mb-10 grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
          <StatCard title="Attendance" value="78.5%" color="text-green-400" />
          <StatCard title="Current CGPA" value="8.24" color="text-indigo-400" />
          <StatCard title="Pending Tasks" value="4" color="text-yellow-400" />
          <StatCard title="Today's Classes" value="5" color="text-blue-400" />
        </section>

        {/* Attendance */}
        <section className="rounded-xl border border-slate-800 bg-slate-900 p-6">
          <h3 className="mb-6 text-xl font-semibold">
            Subject-wise Attendance
          </h3>

          <div className="space-y-6">
            {subjects.map((subject) => (
              <div key={subject.name}>
                <div className="mb-2 flex justify-between text-sm">
                  <span>{subject.name}</span>
                  <span
                    className={
                      subject.attendance >= 75
                        ? "text-green-400"
                        : "text-orange-400"
                    }
                  >
                    {subject.attendance}%
                  </span>
                </div>

                <div className="h-2 rounded-full bg-slate-800">
                  <div
                    className={`h-2 rounded-full ${
                      subject.attendance >= 75
                        ? "bg-green-400"
                        : "bg-orange-400"
                    }`}
                    style={{ width: `${subject.attendance}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </section>

      </main>
    </div>
  );
}

function StatCard({ title, value, color }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900 p-6">
      <p className="text-sm text-slate-400">{title}</p>
      <h3 className={`mt-3 text-3xl font-bold ${color}`}>{value}</h3>
    </div>
  );
}

export default App;