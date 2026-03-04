'use client'

import { useQuery } from '@apollo/client'
import { GetApps } from '@/graphql/queries/getApps.gql'
import { AppType, OrganisationType } from '@/apollo/graphql'
import { FaStar } from 'react-icons/fa'
import { AppCard } from './AppCard'
import { userHasPermission } from '@/utils/access/permissions'

export default function FavouriteAppsSection({
  organisation,
}: {
  organisation: OrganisationType
}) {
  const userCanReadApps = userHasPermission(organisation?.role?.permissions, 'Apps', 'read')

  const { data, loading } = useQuery(GetApps, {
    variables: {
      organisationId: organisation.id,
    },
    skip: !userCanReadApps,
  })

  const apps = (data?.apps as AppType[]) ?? []
  const favouriteApps = apps.filter((app) => app.isFavourite)

  if (loading || favouriteApps.length === 0) return null

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        <FaStar className="text-amber-400" />
        <h2 className="text-lg font-semibold">Favourite Apps</h2>
      </div>
      <div className="grid grid-cols-1 xl:grid-cols-2 1080p:grid-cols-3 gap-6">
        {favouriteApps.map((app) => (
          <AppCard key={app.id} app={app} variant="normal" />
        ))}
      </div>
    </div>
  )
}
