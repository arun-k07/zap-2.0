import { api } from './api';
import { IPAMBlock, IPAMSubnet, CIDRConflictResponse, UtilizationResponse } from '@/types';

export const ipamService = {
  listBlocks: (params?: { provider?: string; environment?: string }) =>
    api.get<IPAMBlock[]>('/ipam/blocks', { params }),

  createBlock: (payload: {
    cidr: string;
    name: string;
    description?: string;
    provider: string;
    region: string;
    environment: string;
    tags?: Record<string, string>;
  }) => api.post<IPAMBlock>('/ipam/blocks', payload),

  createSubnet: (
    blockId: string,
    payload: {
      cidr: string;
      name: string;
      subnet_type: string;
      availability_zone?: string;
      tags?: Record<string, string>;
    }
  ) => api.post<IPAMSubnet>(`/ipam/blocks/${blockId}/subnets`, payload),

  suggestSubnets: (blockId: string, prefixLength: number, count = 5) =>
    api.get(`/ipam/blocks/${blockId}/subnets/suggest`, {
      params: { prefix_length: prefixLength, count },
    }),

  checkConflict: (cidr: string) =>
    api.get<CIDRConflictResponse>('/ipam/conflict-check', { params: { cidr } }),

  getUtilization: () => api.get<UtilizationResponse>('/ipam/utilization'),
};
