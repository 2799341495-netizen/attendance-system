<template>
  <view class="container">
    <web-view :src="url" @message="onMessage"></web-view>
  </view>
</template>

<script>
export default {
  data() {
    return {
      url: 'http://106.54.163.155'
    }
  },
  methods: {
    onMessage(e) {
      console.log('收到消息:', e.detail.data)
    }
  }
}
</script>

<style>
.container {
  width: 100%;
  height: 100vh;
}
</style>
