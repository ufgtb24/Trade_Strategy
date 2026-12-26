/** 单元测试的请求打不到用户开着的后端(.env.test):它有写标注、删扫描的接口,没 mock 的测试会真打过去。那个文件丢了、名字写错了不会报错,这里盯着。 */
import { expect, it } from 'vitest'

it('接口的地址是没有服务的端口', () => {
  expect((import.meta as any).env.VITE_API_BASE).toBe('http://127.0.0.1:9')
})
