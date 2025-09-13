__global__ void NNUE::forward_kernel(const float* input, float* output) {
    // Optimized CUDA implementation
    __shared__ float shared_input[INPUT_SIZE];
    
    // Load input to shared memory
    int tid = threadIdx.x;
    if (tid < INPUT_SIZE) {
        shared_input[tid] = input[tid];
    }
    __syncthreads();
    
    // First layer computation
    float sum = 0.0f;
    for (int i = 0; i < INPUT_SIZE; i++) {
        sum += shared_input[i] * d_weights1[tid * INPUT_SIZE + i];
    }
    sum += d_biases1[tid];
    
    // Clipped ReLU activation
    sum = min(max(sum, 0.0f), 256.0f);
    
    // Output layer
    atomicAdd(output, sum * d_weights2[tid]);
} 