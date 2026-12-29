// Windows applies the budget to the whole process tree, including UBT's
// compiler, linker and cooker children. The calling shell stays outside it.
using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

public sealed class BoroughBackgroundJob : IDisposable
{
    const int ExtendedLimitInformation = 9, CpuRateControlInformation = 15;
    const uint JobMemory = 0x200, PriorityClass = 0x20, KillOnClose = 0x2000;
    const uint Enable = 1, HardCap = 4;
    [StructLayout(LayoutKind.Sequential)]
    struct Limits
    {
        public long ProcessTime, JobTime;
        public uint Flags;
        public UIntPtr MinWorkingSet, MaxWorkingSet;
        public uint ActiveProcesses;
        public UIntPtr Affinity;
        public uint Priority, Scheduling;
        public ulong Reads, Writes, Other, ReadBytes, WriteBytes, OtherBytes;
        public UIntPtr ProcessCommit, JobCommit, PeakProcess, PeakJob;
    }

    [StructLayout(LayoutKind.Sequential)]
    struct Rate { public uint Flags, PercentTimes100; }

    [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)]
    static extern SafeFileHandle CreateJobObject(IntPtr attributes, string name);
    [DllImport("kernel32.dll", SetLastError=true)]
    static extern bool SetInformationJobObject(SafeFileHandle job, int type, ref Limits info, int bytes);
    [DllImport("kernel32.dll", SetLastError=true)]
    static extern bool SetInformationJobObject(SafeFileHandle job, int type, ref Rate info, int bytes);
    [DllImport("kernel32.dll", SetLastError=true)]
    static extern bool QueryInformationJobObject(SafeFileHandle job, int type, out Limits info, int bytes, IntPtr size);
    [DllImport("kernel32.dll", SetLastError=true)]
    static extern bool QueryInformationJobObject(SafeFileHandle job, int type, out Rate info, int bytes, IntPtr size);
    [DllImport("kernel32.dll", SetLastError=true)]
    static extern bool AssignProcessToJobObject(SafeFileHandle job, IntPtr process);

    readonly SafeFileHandle job;
    static void Check(bool success)
    {
        if (!success) throw new Win32Exception(Marshal.GetLastWin32Error());
    }

    public BoroughBackgroundJob()
    {
        // The script serializes builds across terminals. Each job needs its
        // own handle because Windows terminals can have different parent jobs.
        job = CreateJobObject(IntPtr.Zero, null);
        Check(!job.IsInvalid);
        try
        {
            var limits = new Limits {
                Flags = JobMemory | PriorityClass | KillOnClose,
                JobCommit = new UIntPtr(8UL << 30),
                Priority = (uint)ProcessPriorityClass.BelowNormal
            };
            var cap = new Rate { Flags = Enable | HardCap, PercentTimes100 = 2000 };
            Check(SetInformationJobObject(job, ExtendedLimitInformation, ref limits, Marshal.SizeOf(limits)));
            Check(SetInformationJobObject(job, CpuRateControlInformation, ref cap, Marshal.SizeOf(cap)));
        }
        catch { Dispose(); throw; }
    }

    public void Add(Process process)
    {
        Check(AssignProcessToJobObject(job, process.Handle));
    }

    public string Report()
    {
        Limits limits;
        Rate cap;
        Check(QueryInformationJobObject(job, ExtendedLimitInformation, out limits, Marshal.SizeOf(typeof(Limits)), IntPtr.Zero));
        Check(QueryInformationJobObject(job, CpuRateControlInformation, out cap, Marshal.SizeOf(typeof(Rate)), IntPtr.Zero));
        if ((cap.Flags & HardCap)==0 || (limits.Flags & JobMemory)==0)
            throw new InvalidOperationException("Windows did not apply the build budget.");
        return String.Format("Borough job {0}% CPU limit, {1} MiB commit limit, {2} MiB peak",
            cap.PercentTimes100 / 100, limits.JobCommit.ToUInt64() >> 20, limits.PeakJob.ToUInt64() >> 20);
    }

    public void Dispose() { job.Dispose(); }
}
