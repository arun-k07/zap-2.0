import { api } from './api';
import { ResourceTypeSchema, ProvisioningRequest, TerraformPreview } from '@/types';

export const provisioningService = {
  listResourceTypes: (provider?: string) =>
    api.get<ResourceTypeSchema[]>('/provisioning/resource-types', { params: { provider } }),

  getResourceTypeSchema: (resourceType: string) =>
    api.get<ResourceTypeSchema>(`/provisioning/resource-types/${resourceType}`),

  previewTerraform: (payload: {
    resource_type: string;
    resource_name: string;
    environment: string;
    provider: string;
    config: Record<string, unknown>;
    tags?: Record<string, string>;
  }) => api.post<TerraformPreview>('/provisioning/preview', payload),

  createRequest: (payload: {
    resource_type: string;
    resource_name: string;
    environment: string;
    provider: string;
    config: Record<string, unknown>;
    tags?: Record<string, string>;
  }) => api.post<ProvisioningRequest>('/provisioning/requests', payload),

  approveRequest: (requestId: string, approved: boolean, comment?: string) =>
    api.post<ProvisioningRequest>(`/provisioning/requests/${requestId}/approve`, {
      approved,
      comment,
    }),
};
