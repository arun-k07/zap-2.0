import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { ipamService } from '@/services/ipamService';
import { IPAMBlock, UtilizationResponse } from '@/types';

interface IPAMState {
  blocks: IPAMBlock[];
  utilization: UtilizationResponse | null;
  loading: boolean;
  error: string | null;
}

const initialState: IPAMState = {
  blocks: [],
  utilization: null,
  loading: false,
  error: null,
};

export const fetchBlocks = createAsyncThunk(
  'ipam/fetchBlocks',
  async (params?: { provider?: string; environment?: string }) => {
    return await ipamService.listBlocks(params);
  }
);

export const fetchUtilization = createAsyncThunk('ipam/fetchUtilization', async () => {
  return await ipamService.getUtilization();
});

export const createBlock = createAsyncThunk(
  'ipam/createBlock',
  async (payload: Parameters<typeof ipamService.createBlock>[0], { rejectWithValue }) => {
    try {
      return await ipamService.createBlock(payload);
    } catch (err: unknown) {
      const e = err as { message: string };
      return rejectWithValue(e.message);
    }
  }
);

const ipamSlice = createSlice({
  name: 'ipam',
  initialState,
  reducers: {
    clearError(state) { state.error = null; },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchBlocks.pending, (state) => { state.loading = true; })
      .addCase(fetchBlocks.fulfilled, (state, action) => {
        state.loading = false;
        state.blocks = action.payload;
      })
      .addCase(fetchBlocks.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message ?? 'Failed to fetch blocks';
      })
      .addCase(fetchUtilization.fulfilled, (state, action) => {
        state.utilization = action.payload;
      })
      .addCase(createBlock.fulfilled, (state, action) => {
        state.blocks.unshift(action.payload);
      })
      .addCase(createBlock.rejected, (state, action) => {
        state.error = action.payload as string;
      });
  },
});

export const { clearError } = ipamSlice.actions;
export default ipamSlice.reducer;
