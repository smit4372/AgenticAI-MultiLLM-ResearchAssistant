"use client";

import {
    useQuery,
    useMutation,
    useQueryClient,
} from "@tanstack/react-query";

import { ApiError } from "@/lib/api-client";

import {
    listJobs,
    createJob,
    executeJob,
    getJob,
    getReport,
} from "@/lib/research-api";

export function useJobs(userId: string) {
    return useQuery({
        queryKey: ["jobs", userId],
        queryFn: listJobs,

        refetchInterval: (query) => {
            const error = query.state.error;

            if (
                error instanceof ApiError &&
                error.status === 401
            ) {
                return false;
            }

            const jobs = query.state.data;

            const hasActiveJobs = jobs?.some(
                (job) =>
                    job.status === "pending" ||
                    job.status === "running",
            );

            return hasActiveJobs ? 3000 : false;
        },

        refetchIntervalInBackground: false,
    });
}

export function useCreateJob(userId: string) {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: createJob,

        onSuccess: async () => {
            await queryClient.invalidateQueries({
                queryKey: ["jobs", userId],
            });
        },
    });
}

export function useExecuteJob(userId: string) {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: executeJob,

        onSettled: async () => {
            await queryClient.invalidateQueries({
                queryKey: ["jobs", userId],
            });
        },
    });
}

export function useJob(userId: string, jobId: string) {
  return useQuery({
    queryKey: ["job", userId, jobId],
    queryFn: () => getJob(jobId),

    refetchInterval: (query) => {
      if (query.state.error) return false;

      const status = query.state.data?.status;

      return status === "pending" ||
        status === "running"
        ? 3000
        : false;
    },

    refetchIntervalInBackground: false,
  });
}

export function useReport(
  userId: string,
  jobId: string,
  enabled: boolean,
) {
  return useQuery({
    queryKey: ["report", userId, jobId],
    queryFn: () => getReport(jobId),
    enabled,
  });
}