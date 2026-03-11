import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { provisioningService } from '@/services/provisioningService';
import { ResourceTypeSchema, ProvisioningRequest, TerraformPreview } from '@/types';

interface ProvisioningState {
  resourceTypes: ResourceTypeSchema[];
  requests: ProvisioningRequest[];
  preview: TerraformPreview | null;
  loading: boolean;
  error: string | null;
}

const initialState: ProvisioningState = {
  resourceTypes: [],
  requests: [],
  preview: null,
  loading: false,
  error: null,
};

export const fetchResourceTypes = createAsyncThunk(
  'provisioning/fetchResourceTypes',
  async (provider?: string) => provisioningService.listResourceTypes(provider)
);

export const previewTerraform = createAsyncThunk(
  'provisioning/preview',
  async (payload: Parameters<typeof provisioningService.previewTerraform>[0], { rejectWithValue }) => {
    try {
      return await provisioningService.previewTerraform(payload);
    } catch (err: unknown) {
      const e = err as { message: string };
      return rejectWithValue(e.message);
    }
  }
);

export const submitProvisioningRequest = createAsyncThunk(
  'provisioning/submit',
  async (payload: Parameters<typeof provisioningService.createRequest>[0], { rejectWithValue }) => {
    try {
      return await provisioningService.createRequest(payload);
    } catch (err: unknown) {
      const e = err as { message: string };
      return rejectWithValue(e.message);
    }
  }
);

const provisioningSlice = createSlice({
  name: 'provisioning',
  initialState,
  reducers: {
    clearPreview(state) { state.preview = null; },
    clearError(state) { state.error = null; },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchResourceTypes.fulfilled, (state, action) => {
        state.resourceTypes = action.payload;
      })
      .addCase(previewTerraform.pending, (state) => {
        state.loading = true;
        state.preview = null;
      })
      .addCase(previewTerraform.fulfilled, (state, action) => {
        state.loading = false;
        state.preview = action.payload;
      })
      .addCase(previewTerraform.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload as string;
      })
      .addCase(submitProvisioningRequest.fulfilled, (state, action) => {
        state.requests.unshift(action.payload);
      })
      .addCase(submitProvisioningRequest.rejected, (state, action) => {
        state.error = action.payload as string;
      });
  },
});

export const { clearPreview, clearError } = provisioningSlice.actions;
export default provisioningSlice.reducer;
